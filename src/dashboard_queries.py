# Step 8.6.2 - Dashboard data access layer
# Purpose: Centralize analytical SQL queries,
# database connectivity and data retrieval

from pathlib import Path
from datetime import timedelta

import pandas as pd
import streamlit as st

from sqlalchemy import text, bindparam
from src.dashboard_db import get_reader_engine


PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Step 8.4.4.1 - Initialize database connection

@st.cache_resource
def get_engine():
    return get_reader_engine()


# Step 8.4.4.2 - Retrieve available filter options

@st.cache_data(ttl=300)
def load_filter_options():

    with get_engine().connect() as connection:

        min_date, max_date = connection.execute(
            text("""
                SELECT
                    DATE(MIN(created_date)),
                    DATE(MAX(created_date))
                FROM service_requests
            """)
        ).one()

        boroughs = connection.execute(
            text("""
                SELECT DISTINCT borough
                FROM service_requests
                WHERE borough IS NOT NULL
                ORDER BY borough
            """)
        ).scalars().all()

        complaint_types = connection.execute(
            text("""
                SELECT DISTINCT complaint_type
                FROM service_requests
                WHERE complaint_type IS NOT NULL
                ORDER BY complaint_type
            """)
        ).scalars().all()

    return min_date, max_date, boroughs, complaint_types


# Step 8.4.4.3 - Build parameterized SQL filters

def build_filters(
    start_date,
    end_date,
    selected_boroughs,
    selected_types
):

    conditions = [
        "created_date >= :start_date",
        "created_date < :end_date"
    ]

    params = {
        "start_date": start_date,
        "end_date": end_date + timedelta(days=1)
    }

    expanding_params = []

    if selected_boroughs:

        conditions.append("borough IN :boroughs")

        params["boroughs"] = selected_boroughs

        expanding_params.append(
            bindparam("boroughs", expanding=True)
        )

    if selected_types:

        conditions.append("complaint_type IN :complaint_types")

        params["complaint_types"] = selected_types

        expanding_params.append(
            bindparam("complaint_types", expanding=True)
        )

    where_clause = " AND ".join(conditions)

    return where_clause, params, expanding_params


# Step 8.4.5.1 - Calculate five dynamic business KPIs
# Business Question: What is the overall complaint demand,
# recorded closure performance and resolution efficiency
# for the selected filters?

@st.cache_data(ttl=300)
def get_filtered_kpis(
    start_date,
    end_date,
    selected_boroughs,
    selected_types
):

    where_clause, params, expanding_params = build_filters(
        start_date,
        end_date,
        selected_boroughs,
        selected_types
    )

    query = text(f"""
        WITH filtered AS (

            SELECT
                unique_key,
                is_closed,
                resolution_hours,
                over_72_hours

            FROM service_requests

            WHERE {where_clause}
        ),

        ranked AS (

            SELECT
                resolution_hours,

                ROW_NUMBER() OVER (
                    ORDER BY resolution_hours, unique_key
                ) AS rn,

                COUNT(*) OVER () AS total

            FROM filtered

            WHERE resolution_hours IS NOT NULL
        ),

        median_stats AS (

            SELECT
                AVG(resolution_hours) AS median_hours

            FROM ranked

            WHERE rn IN (
                FLOOR((total + 1) / 2),
                CEIL((total + 1) / 2)
            )
        ),

        totals AS (

            SELECT
                COUNT(DISTINCT unique_key) AS total_requests,

                COUNT(
                    CASE WHEN is_closed = 1 THEN 1 END
                ) AS recorded_closed,

                COUNT(
                    CASE WHEN is_closed = 0 THEN 1 END
                ) AS no_recorded_closure,

                COUNT(resolution_hours) AS valid_durations,

                COUNT(
                    CASE
                        WHEN over_72_hours = 1
                        AND resolution_hours IS NOT NULL
                        THEN 1
                    END
                ) AS over_72_count

            FROM filtered
        )

        SELECT
            totals.total_requests,

            totals.recorded_closed,

            totals.no_recorded_closure,

            totals.valid_durations,

            totals.over_72_count,

            ROUND(
                100.0 * totals.recorded_closed /
                NULLIF(totals.total_requests, 0),
                2
            ) AS closure_rate_pct,

            ROUND(
                median_stats.median_hours,
                2
            ) AS median_hours,

            ROUND(
                100.0 * totals.over_72_count /
                NULLIF(totals.valid_durations, 0),
                2
            ) AS over_72_pct

        FROM totals
        CROSS JOIN median_stats
    """)

    query = query.bindparams(*expanding_params)

    with get_engine().connect() as connection:

        result = connection.execute(
            query,
            params
        ).mappings().one()

    return dict(result)

# Step 8.4.7.1 - Calculate group medians using SQL window functions
# Business Question: Which groups have the longest typical resolution time?

def build_group_median_query(group_column, where_clause):

    return f"""
        WITH filtered AS (
            SELECT {group_column}, unique_key, resolution_hours
            FROM service_requests
            WHERE {where_clause}
        ),
        totals AS (
            SELECT {group_column}, COUNT(*) AS total_requests,
                COUNT(resolution_hours) AS valid_durations
            FROM filtered
            GROUP BY {group_column}
            HAVING COUNT(resolution_hours) >= 100
        ),
        ranked AS (
            SELECT {group_column}, resolution_hours,
                ROW_NUMBER() OVER (
                    PARTITION BY {group_column}
                    ORDER BY resolution_hours, unique_key
                ) AS rn,
                COUNT(*) OVER (PARTITION BY {group_column}) AS total
            FROM filtered
            WHERE resolution_hours IS NOT NULL
        ),
        medians AS (
            SELECT {group_column}, AVG(resolution_hours) AS median_hours
            FROM ranked
            WHERE rn IN (FLOOR((total + 1) / 2.0), CEIL((total + 1) / 2.0))
            GROUP BY {group_column}
        )
        SELECT totals.{group_column}, totals.total_requests,
            totals.valid_durations, medians.median_hours,
            medians.median_hours / 24.0 AS median_days
        FROM totals
        JOIN medians ON totals.{group_column} = medians.{group_column}
        ORDER BY medians.median_hours DESC, totals.{group_column}
        LIMIT 10
    """


# Step 8.4.6.2 - Retrieve filtered chart data
# Business Question: How are sampled complaints
# distributed across time and geographic boroughs?

@st.cache_data(ttl=300)
def get_chart_data(
    analysis_name,
    start_date,
    end_date,
    selected_boroughs,
    selected_types
):

    where_clause, params, expanding_params = build_filters(
        start_date,
        end_date,
        selected_boroughs,
        selected_types
    )

    queries = {

        "monthly_volume": f"""
            SELECT
                created_year,
                created_month,
                COUNT(*) AS requests
            FROM service_requests
            WHERE {where_clause}
            GROUP BY created_year, created_month
            ORDER BY created_year, created_month
        """,

        "borough_volume": f"""
            SELECT
                borough,
                COUNT(*) AS requests
            FROM service_requests
            WHERE {where_clause}
            GROUP BY borough
            ORDER BY requests DESC, borough
        """,

        "complaint_volume": f"""
            SELECT
                complaint_type,
                COUNT(*) AS requests
            FROM service_requests
            WHERE {where_clause}
            GROUP BY complaint_type
            ORDER BY requests DESC, complaint_type
            LIMIT 10
        """,

        "agency_volume": f"""
            SELECT
                agency,
                COUNT(*) AS requests
            FROM service_requests
            WHERE {where_clause}
            GROUP BY agency
            ORDER BY requests DESC, agency
            LIMIT 10
        """,

        "weekday_hour_volume": f"""
            SELECT
                created_weekday,
                created_hour,
                COUNT(*) AS requests

            FROM service_requests

            WHERE {where_clause}

            GROUP BY created_weekday, created_hour
        """,

        # Step 8.4.7.2 - How are recorded complaint statuses distributed?
        "status_distribution": f"""
            SELECT COALESCE(NULLIF(TRIM(status), ''), 'Unspecified') AS status,
                COUNT(*) AS requests
            FROM service_requests
            WHERE {where_clause}
            GROUP BY COALESCE(NULLIF(TRIM(status), ''), 'Unspecified')
            ORDER BY requests DESC, status
        """,

        # Step 8.4.7.3 - Which agencies have the lowest recorded closure rates?
        "agency_closure": f"""
            SELECT agency, COUNT(*) AS total_requests,
                COUNT(CASE WHEN is_closed = 1 THEN 1 END) AS recorded_closed,
                COUNT(CASE WHEN is_closed = 0 THEN 1 END) AS no_recorded_closure,
                100.0 * COUNT(CASE WHEN is_closed = 1 THEN 1 END)
                    / NULLIF(COUNT(*), 0) AS closure_rate_pct
            FROM service_requests
            WHERE {where_clause}
            GROUP BY agency
            HAVING COUNT(*) >= 100
            ORDER BY closure_rate_pct, agency
            LIMIT 10
        """,

        # Step 8.4.7.4 - Which complaint categories have the longest medians?
        "complaint_median": build_group_median_query("complaint_type", where_clause),

        # Step 8.4.7.5 - Which agencies have the longest medians?
        "agency_median": build_group_median_query("agency", where_clause),

        # Step 8.4.7.6 - How are valid resolution durations distributed?
        "resolution_durations": f"""
            SELECT resolution_hours
            FROM service_requests
            WHERE {where_clause} AND resolution_hours IS NOT NULL
        """,

                # Step 8.4.8.2 - Geographic data coverage
        # Business Question: How many complaints have
        # usable coordinates in each borough?

        "geographic_coverage": f"""
            SELECT
                borough,
                COUNT(*) AS total_requests,

                COUNT(
                    CASE
                        WHEN has_valid_coordinates = 1
                        THEN 1
                    END
                ) AS valid_coordinates,

                COUNT(*) - COUNT(
                    CASE
                        WHEN has_valid_coordinates = 1
                        THEN 1
                    END
                ) AS invalid_coordinates

            FROM service_requests

            WHERE {where_clause}

            GROUP BY borough

            ORDER BY total_requests DESC, borough
        """,

        # Step 8.4.8.3 - Geographic hotspot aggregation
        # Business Question: Which geographic grid cells
        # contain the highest complaint concentrations?

        "geographic_hotspots": f"""
            SELECT
                FLOOR(latitude * 100) / 100
                    AS latitude_grid,

                FLOOR(longitude * 100) / 100
                    AS longitude_grid,

                COUNT(*) AS total_requests

            FROM service_requests

            WHERE {where_clause}
              AND has_valid_coordinates = 1

            GROUP BY latitude_grid, longitude_grid

            ORDER BY total_requests DESC,
                     latitude_grid,
                     longitude_grid
        """,

        # Step 8.4.9.2 - Dynamic complaint prioritization
        # combine high volume and slow median resolution?

        "priority_analysis": f"""

            WITH filtered AS (

                SELECT
                    unique_key,
                    complaint_type,
                    resolution_hours

                FROM service_requests

                WHERE {where_clause}
            ),

            complaint_totals AS (

                SELECT
                    complaint_type,
                    COUNT(*) AS total_requests

                FROM filtered

                GROUP BY complaint_type
            ),

            ranked_durations AS (

                SELECT
                    complaint_type,
                    resolution_hours,

                    ROW_NUMBER() OVER (
                        PARTITION BY complaint_type
                        ORDER BY resolution_hours, unique_key
                    ) AS rn,

                    COUNT(*) OVER (
                        PARTITION BY complaint_type
                    ) AS valid_durations

                FROM filtered

                WHERE resolution_hours IS NOT NULL
            ),

            complaint_medians AS (

                SELECT
                    complaint_type,
                    valid_durations,
                    AVG(resolution_hours) AS median_hours

                FROM ranked_durations

                WHERE valid_durations >= 100
                  AND rn IN (
                    FLOOR((valid_durations + 1) / 2),
                    CEIL((valid_durations + 1) / 2)
                  )

                GROUP BY complaint_type, valid_durations
            ),

            eligible_categories AS (

                SELECT
                    t.complaint_type,
                    t.total_requests,
                    m.valid_durations,
                    m.median_hours

                FROM complaint_totals t

                INNER JOIN complaint_medians m
                    ON t.complaint_type = m.complaint_type
            ),

            ranked_volumes AS (

                SELECT
                    *,

                    ROW_NUMBER() OVER (
                        ORDER BY total_requests, complaint_type
                    ) AS volume_rank,

                    COUNT(*) OVER () AS category_count

                FROM eligible_categories
            ),

            volume_threshold AS (

                SELECT
                    SUM(
                        total_requests *
                        GREATEST(
                            0,
                            1 - ABS(
                                volume_rank -
                                (1 + (category_count - 1) * 0.75)
                            )
                        )
                    ) AS high_volume_threshold

                FROM ranked_volumes
            )

            SELECT
                complaint_type,
                total_requests,
                valid_durations,
                median_hours,
                median_hours / 24.0 AS median_days,
                high_volume_threshold,

                CASE
                    WHEN total_requests >= high_volume_threshold
                     AND median_hours > 72
                    THEN 1
                    ELSE 0
                END AS is_high_priority

            FROM eligible_categories

            CROSS JOIN volume_threshold

            ORDER BY total_requests DESC, complaint_type
        """
    }

    query = text(queries[analysis_name])

    query = query.bindparams(*expanding_params)

    with get_engine().connect() as connection:

        result = pd.read_sql_query(
            query,
            connection,
            params=params
        )

    return result


# Step 8.4.6.12 - Calculate weekday-hour sampling exposure
# Purpose: Account for unequal sampling across time periods

@st.cache_data(ttl=300)
def calculate_hourly_exposure(start_date, end_date):

    sampling_file = (
        PROJECT_ROOT
        / "data"
        / "raw"
        / "checkpoints_2025"
        / "sampling_periods.csv"
    )

    periods = pd.read_csv(sampling_file)

    periods["start"] = pd.to_datetime(periods["start"])

    periods["end"] = pd.to_datetime(periods["end"])

    filter_start = pd.Timestamp(start_date)

    filter_end = (
        pd.Timestamp(end_date)
        + pd.Timedelta(days=1)
    )

    sampled_hours = []

    for row in periods.itertuples(index=False):

        interval_start = max(row.start, filter_start)

        interval_end = min(row.end, filter_end)

        if interval_start < interval_end:

            hours = pd.date_range(
                start=interval_start,
                end=interval_end,
                freq="h",
                inclusive="left"
            )

            sampled_hours.extend(hours)

    exposure_df = pd.DataFrame({
        "timestamp": pd.to_datetime(sampled_hours)
    })

    exposure_df = exposure_df.drop_duplicates()

    exposure_df["weekday"] = (
        exposure_df["timestamp"].dt.day_name()
    )

    exposure_df["hour"] = (
        exposure_df["timestamp"].dt.hour
    )

    return exposure_df


# Step 8.4.10.2 - Retrieve paginated complaint records
# Business Question: Which individual complaint records
# contribute to the selected analytical results?

@st.cache_data(ttl=300, max_entries=100)
def get_filtered_records(
    start_date,
    end_date,
    selected_boroughs,
    selected_types,
    page_size,
    offset
):

    where_clause, params, expanding_params = build_filters(
        start_date,
        end_date,
        selected_boroughs,
        selected_types
    )

    params["page_size"] = page_size
    params["offset"] = offset

    query = text(f"""
        SELECT
            unique_key,
            created_date,
            closed_date,
            agency,
            complaint_type,
            borough,
            status,
            is_closed,
            resolution_hours,
            over_72_hours

        FROM service_requests

        WHERE {where_clause}

        ORDER BY created_date DESC, unique_key DESC

        LIMIT :page_size
        OFFSET :offset
    """)

    query = query.bindparams(*expanding_params)

    with get_engine().connect() as connection:

        records_df = pd.read_sql_query(
            query,
            connection,
            params=params
        )

    return records_df