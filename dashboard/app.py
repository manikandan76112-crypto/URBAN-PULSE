# Step 8.4.4 - Implement global dashboard filters
# Business Question: How many sampled complaints match
# the selected date range, boroughs and complaint categories?

import pandas as pd
import plotly.express as px
import sys
from pathlib import Path
from datetime import timedelta

import streamlit as st
from sqlalchemy import text, bindparam
# Step 8.4.8.5 - Import logarithmic transformation

from math import log10


# Locate the project root

PROJECT_ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(PROJECT_ROOT / "src"))

from dashboard_db import get_reader_engine


# Configure dashboard page

st.set_page_config(
    page_title="UrbanPulse | NYC 311 Analytics",
    page_icon="🏙️",
    layout="wide"
)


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



# Step 8.4.4.5 - Dashboard header

st.title("UrbanPulse")

st.subheader(
    "NYC 311 Citizen Complaint Intelligence "
    "& Resolution Analytics"
)

st.caption("2025 NYC 311 Sampled Complaint Dataset")

st.divider()


# Load filter options from MySQL

try:

    min_date, max_date, boroughs, complaint_types = (
        load_filter_options()
    )

except Exception:

    st.error(
        "Unable to retrieve filter options. "
        "Please check the database connection."
    )

    st.stop()


if min_date is None or max_date is None:

    st.warning("No complaint records are available.")

    st.stop()


# Step 8.4.4.6 - Create sidebar filters with reset functionality

st.sidebar.header("Dashboard Filters")


def reset_filters():

    st.session_state["dashboard_dates"] = (
        min_date, max_date
    )

    st.session_state["dashboard_boroughs"] = []

    st.session_state["dashboard_types"] = []


st.sidebar.button(
    "Reset Filters",
    on_click=reset_filters
)


selected_dates = st.sidebar.date_input(
    "Created date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
    key="dashboard_dates"
)


selected_boroughs = st.sidebar.multiselect(
    "Borough",
    options=boroughs,
    default=[],
    key="dashboard_boroughs"
)


selected_types = st.sidebar.multiselect(
    "Complaint type",
    options=complaint_types,
    default=[],
    key="dashboard_types"
)


st.sidebar.caption(
    "Leaving borough or complaint type empty "
    "includes all available values."
)

# Step 8.4.4.6.1 - Validate and unpack selected date range

if len(selected_dates) != 2:

    st.info("Please select both a start and an end date.")

    st.stop()

start_date, end_date = selected_dates

# Step 8.4.5.2 - Retrieve filtered KPI results

try:

    kpis = get_filtered_kpis(
        start_date,
        end_date,
        selected_boroughs,
        selected_types
    )

except Exception:

    st.error("Unable to retrieve filtered KPI results.")

    st.stop()


# Step 8.4.5.3 - Format nullable KPI values

def format_kpi(value, suffix=""):

    if value is None:
        return "N/A"

    return f"{value:,.2f}{suffix}"


# Step 8.4.5.4 - Display executive KPI cards

st.subheader("Executive Overview")

col1, col2, col3, col4, col5 = st.columns(5)


with col1:

    st.metric(
        "Total Requests",
        f"{kpis['total_requests']:,}"
    )


with col2:

    st.metric(
        "Recorded Closure Rate",
        format_kpi(kpis["closure_rate_pct"], "%")
    )


with col3:

    st.metric(
        "No Recorded Closure",
        f"{kpis['no_recorded_closure']:,}"
    )


with col4:

    st.metric(
        "Median Resolution",
        format_kpi(kpis["median_hours"], " hrs")
    )


with col5:

    st.metric(
        "Over 72 Hours",
        format_kpi(kpis["over_72_pct"], "%")
    )


# Display analytical context

st.caption(
    f"Valid resolution durations: "
    f"{kpis['valid_durations']:,} | "
    f"Durations exceeding 72 hours: "
    f"{kpis['over_72_count']:,}"
)

st.caption(
    "Closure is defined by recorded closure date. "
    "The 72-hour threshold is an illustrative benchmark, "
    "not an official service-level agreement."
)


# Step 8.4.5.5 - Handle empty filtered results

if kpis["total_requests"] == 0:

    st.warning(
        "No complaints match the selected filters. "
        "Please adjust your selections."
    )

    st.stop()

st.divider()

# Step 8.4.6.6 - Initialize dashboard page navigation
# Purpose: Organize analytical visualizations by business use

st.sidebar.divider()

selected_page = st.sidebar.radio(
    "Navigation",
    options=[
        "Executive Overview",
        "Complaint Demand",
        "Resolution Performance",
        "Geographic Intelligence"
    ],
    key="selected_page"
)


# Step 8.4.6.7 - Create reusable chart retrieval helper

def load_selected_chart(analysis_name):

    return get_chart_data(
        analysis_name,
        start_date,
        end_date,
        selected_boroughs,
        selected_types
    )


# Step 8.4.6.8 - Create reusable horizontal bar chart

def display_bar_chart(
    data,
    category,
    title,
    color
):

    fig = px.bar(
        data,
        x="requests",
        y=category,
        orientation="h",
        text="requests",
        title=title,
        labels={
            "requests": "Sampled Complaint Requests",
            category: category.replace("_", " ").title()
        }
    )

    fig.update_traces(
        marker_color=color,
        texttemplate="%{text:,}"
    )

    fig.update_yaxes(
        autorange="reversed"
    )

    fig.update_layout(height=500)

    st.plotly_chart(
        fig,
        use_container_width=True
    )


# Step 8.4.7.7 - Show complaint status counts and shares
# Business Question: What is the mix of recorded administrative statuses?

def display_status_distribution(data):

    st.caption(
        "Status is the recorded administrative label. Recorded closure is "
        "defined separately using the presence of a closure date."
    )

    if data.empty:
        st.info("No complaint statuses are available for these filters.")
        return

    data = data.assign(percentage=100 * data["requests"] / data["requests"].sum())
    scale = st.radio("Request count scale", ["Linear", "Logarithmic"], horizontal=True)

    fig = px.bar(
        data, x="status", y="requests", text="requests",
        log_y=scale == "Logarithmic",
        hover_data={"percentage": ":.2f"},
        labels={"status": "Recorded status", "requests": "Requests",
                "percentage": "Share of requests (%)"},
        title="Sampled Requests by Recorded Status"
    )
    fig.update_traces(marker_color="#168a7c", texttemplate="%{text:,}")
    fig.update_layout(height=380)
    st.plotly_chart(fig, width="stretch")
    with st.expander("View complaint status data"):
        st.dataframe(
            data, hide_index=True, width="stretch",
            column_config={
                "status": "Recorded status",
                "requests": st.column_config.NumberColumn("Requests", format="%d"),
                "percentage": st.column_config.NumberColumn("Share (%)", format="%.2f")
            }
        )


# Step 8.4.7.8 - Visualize the SQL rankings with their sample sizes
# Business Question: Where are closure rates lowest and median durations longest?

def display_resolution_ranking(data, category, title, value, color, minimum_message, table_label):

    st.caption(minimum_message)

    if data.empty:
        st.info(f"{title}. No groups meet the minimum sample-size requirement for these filters.")
        return

    labels = {
        "agency": "Agency", "complaint_type": "Complaint category",
        "total_requests": "Total requests", "recorded_closed": "Recorded closures",
        "no_recorded_closure": "Without recorded closure",
        "closure_rate_pct": "Recorded closure (%)", "valid_durations": "Valid durations",
        "median_hours": "Median duration (hours)", "median_days": "Median duration (days)"
    }
    hover_data = {
        column: ":.2f" if column in ("median_hours", "median_days", "closure_rate_pct") else ":,d"
        for column in data.columns if column not in (category, value)
    }
    hover_data[value] = ":,.2f"

    fig = px.bar(
        data, x=value, y=category, orientation="h", text=value,
        labels=labels, hover_data=hover_data, title=title
    )
    fig.update_traces(marker_color=color, texttemplate="%{text:,.2f}")
    fig.update_yaxes(autorange="reversed", categoryorder="array", categoryarray=data[category].tolist())
    fig.update_layout(height=max(300, 32 * len(data) + 100))
    if value == "closure_rate_pct":
        fig.update_xaxes(range=[0, 100], ticksuffix="%")
    st.plotly_chart(fig, width="stretch")

    with st.expander(table_label):
        st.dataframe(
            data, hide_index=True, width="stretch",
            column_config={
                column: st.column_config.NumberColumn(
                    labels[column], format="%.2f" if column in (
                        "median_hours", "median_days", "closure_rate_pct"
                    ) else "%d"
                ) if column != category else labels[column]
                for column in data.columns
            }
        )


# Step 8.4.7.9 - Calculate distribution statistics from valid durations
# Business Question: How dispersed and skewed are resolution durations?

def calculate_resolution_statistics(durations):

    if durations.empty:
        return None

    q1, q3, p95 = durations.quantile([0.25, 0.75, 0.95])
    iqr = q3 - q1
    lower_fence, upper_fence = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    outliers = int(((durations < lower_fence) | (durations > upper_fence)).sum())

    return {
        "mean": durations.mean(), "median": durations.median(),
        "std": durations.std(), "q1": q1, "q3": q3, "iqr": iqr,
        "skewness": durations.skew(), "kurtosis": durations.kurt(),
        "p95": p95, "outliers": outliers,
        "outlier_pct": 100 * outliers / len(durations)
    }


# Step 8.4.7.10 - Visualize the full and zoomed duration distributions
# Business Question: How concentrated are durations and how long is the upper tail?

def display_resolution_distribution(data):

    durations = data["resolution_hours"].dropna().astype(float)
    stats = calculate_resolution_statistics(durations)

    if stats is None:
        st.info("No valid resolution durations are available for these filters.")
        return

    statistic_labels = {
        "mean": "Mean (hours)", "median": "Median (hours)",
        "std": "Sample standard deviation (hours)", "q1": "Q1 (hours)",
        "q3": "Q3 (hours)", "iqr": "IQR (hours)",
        "skewness": "Skewness", "kurtosis": "Excess kurtosis"
    }
    statistics_table = pd.DataFrame({
        "Statistic": list(statistic_labels.values()),
        "Value": [f"{stats[key]:,.2f}" if pd.notna(stats[key]) else "N/A"
                  for key in statistic_labels]
    })
    col1, col2, col3 = st.columns(3)
    col1.metric("Valid durations", f"{len(durations):,}")
    col2.metric("IQR outliers", f"{stats['outliers']:,} ({stats['outlier_pct']:.2f}%)")
    col3.metric("95th percentile", f"{stats['p95']:,.2f} hrs")
    st.caption(
        "Outliers fall below Q1 − 1.5 × IQR or above Q3 + 1.5 × IQR. "
        "All valid durations contribute to the statistics. Sample standard deviation, "
        "skewness and excess kurtosis are unavailable when the sample is too small."
    )

    view = st.radio("Distribution view", ["Full distribution", "Zoomed to 95th percentile"], horizontal=True)
    zoomed = view == "Zoomed to 95th percentile"
    # Re-bin the visible data to reveal its shape while retaining the full-sample box plot.
    visible = durations[durations <= stats["p95"]] if zoomed else durations

    histogram = px.histogram(
        visible.to_frame(name="resolution_hours"), x="resolution_hours", nbins=50,
        labels={"resolution_hours": "Resolution duration (hours)"},
        title="Resolution Duration Histogram"
    )
    histogram.update_traces(marker_color="#168a7c")
    histogram.update_yaxes(title="Valid durations")

    box = px.box(
        durations.to_frame(name="resolution_hours"), x="resolution_hours", points="outliers",
        labels={"resolution_hours": "Resolution duration (hours)"},
        title="Resolution Duration Box Plot"
    )
    box.update_traces(marker_color="#5084a5", quartilemethod="linear")
    if zoomed:
        upper_limit = max(float(stats["p95"]), 0.01)
        histogram.update_traces(xbins=dict(start=0, end=upper_limit, size=upper_limit / 50))
        histogram.update_xaxes(range=[0, upper_limit])
        box.update_xaxes(range=[0, upper_limit])
        st.caption(
            f"Zoom displays {len(visible):,} durations at or below P95. "
            f"{len(durations) - len(visible):,} longer durations are outside the zoom. "
            "Box-plot quartiles and outlier calculations use all valid durations."
        )
    histogram.update_layout(height=340)
    box.update_layout(height=340)

    histogram_col, box_col = st.columns(2)
    with histogram_col:
        st.plotly_chart(histogram, width="stretch")
    with box_col:
        st.plotly_chart(box, width="stretch")

    with st.expander("View descriptive statistics"):
        st.dataframe(statistics_table, hide_index=True, width="stretch")


# Step 8.4.7.11 - Compare durations against the illustrative 72-hour benchmark
# Business Question: What share of valid durations exceeds 72 hours?

def display_prolonged_resolution(data):

    st.caption(
        "72 hours is an illustrative analytical benchmark, not an official service-level agreement. "
        "Shares use valid recorded resolution durations; requests with missing durations are excluded."
    )
    durations = data["resolution_hours"].dropna()
    if durations.empty:
        st.info("No valid resolution durations are available for this comparison.")
        return

    prolonged_count = int((durations > 72).sum())
    comparison = pd.DataFrame({
        "duration_band": ["Within 72 hours (≤72)", "Exceeding 72 hours (>72)"],
        "requests": [len(durations) - prolonged_count, prolonged_count]
    })
    comparison["percentage"] = 100 * comparison["requests"] / len(durations)

    fig = px.bar(
        comparison, x="duration_band", y="requests", color="duration_band",
        text="percentage", hover_data={"percentage": ":.2f"},
        labels={"duration_band": "Duration band", "requests": "Valid durations",
                "percentage": "Share (%)"},
        color_discrete_sequence=["#168a7c", "#5084a5"],
        title="Valid Durations Within and Exceeding 72 Hours"
    )
    fig.update_traces(texttemplate="%{text:.2f}%")
    fig.update_layout(showlegend=False, height=380)
    st.plotly_chart(fig, width="stretch")
    with st.expander("View 72-hour duration comparison data"):
        st.dataframe(
            comparison, hide_index=True, width="stretch",
            column_config={"duration_band": "Duration band", "requests": "Valid durations",
                           "percentage": st.column_config.NumberColumn("Share (%)", format="%.2f")}
        )


# Step 8.4.6.9 - Executive Overview page
# distributed across time and boroughs?

if selected_page == "Executive Overview":

    st.subheader("Complaint Demand Trends")

    monthly_df = load_selected_chart("monthly_volume")

    borough_df = load_selected_chart("borough_volume")

    monthly_df["month"] = pd.to_datetime({
        "year": monthly_df["created_year"],
        "month": monthly_df["created_month"],
        "day": 1
    })

    month_index = pd.period_range(
        start=start_date,
        end=end_date,
        freq="M"
    ).to_timestamp()

    monthly_df = (
        monthly_df
        .set_index("month")["requests"]
        .reindex(month_index, fill_value=0)
        .rename_axis("month")
        .reset_index()
    )

    monthly_fig = px.line(
        monthly_df,
        x="month",
        y="requests",
        markers=True,
        title="Monthly Sampled Complaint Volume",
        labels={
            "month": "Month",
            "requests": "Complaint Requests"
        }
    )

    monthly_fig.update_traces(
        line_color="#3b82f6",
        line_width=3,
        marker_size=8
    )

    monthly_fig.update_xaxes(
        tickformat="%b %Y"
    )

    st.plotly_chart(
        monthly_fig,
        use_container_width=True
    )

    st.caption(
        "Monthly counts represent sampled complaint records, "
        "not complete citywide monthly totals."
    )

    display_bar_chart(
        borough_df,
        "borough",
        "Sampled Complaint Volume by Borough",
        "#168a7c"
    )

    st.caption(
        "Complaint counts are not adjusted for borough "
        "population or reporting behaviour."
    )


# Step 8.4.6.10 - Complaint Demand page
# Business Question: Which complaints have the highest
# demand and which agencies receive them?

elif selected_page == "Complaint Demand":

    st.subheader("Complaint Demand Analysis")

    complaint_df = load_selected_chart("complaint_volume")
    agency_df = load_selected_chart("agency_volume")

    display_bar_chart(
        complaint_df,
        "complaint_type",
        "Top 10 Complaint Categories by Volume",
        "#168a7c"
    )

    display_bar_chart(
        agency_df,
        "agency",
        "Top 10 Agencies by Complaint Workload",
        "#5084a5"
    )

    st.caption(
        "Agency workload measures sampled complaint volume, "
        "not agency efficiency."
    )

    # Step 8.4.6.13 - Visualize exposure-adjusted demand
    # Business Question: Which sampled weekday-hour periods
    # have the highest complaint reporting intensity?

    st.divider()

    st.subheader("Weekday and Hourly Complaint Demand")

    try:

        hourly_df = load_selected_chart(
            "weekday_hour_volume"
        )

        exposure_df = calculate_hourly_exposure(
            start_date,
            end_date
        )

    except Exception as e:

        st.warning(
            "Unable to calculate hourly demand. "
            "Please check the sampling metadata file."
        )

        st.caption(f"Error: {e}")

    else:

        weekday_order = [
            "Monday",
            "Tuesday",
            "Wednesday",
            "Thursday",
            "Friday",
            "Saturday",
            "Sunday"
        ]

        hour_order = list(range(24))

        # Create complaint count matrix

        complaint_matrix = hourly_df.pivot_table(
            index="created_weekday",
            columns="created_hour",
            values="requests",
            aggfunc="sum",
            fill_value=0
        ).reindex(
            index=weekday_order,
            columns=hour_order,
            fill_value=0
        )

        # Create sampled-hour exposure matrix

        exposure_matrix = pd.crosstab(
            exposure_df["weekday"],
            exposure_df["hour"]
        ).reindex(
            index=weekday_order,
            columns=hour_order,
            fill_value=0
        )

        # Calculate complaints per sampled hour

        demand_matrix = complaint_matrix.div(
            exposure_matrix.where(
                exposure_matrix > 0
            )
        )

        # Create interactive heatmap

        heatmap_fig = px.imshow(
            demand_matrix,
            aspect="auto",
            color_continuous_scale="YlGnBu",
            labels={
                "x": "Hour of Day",
                "y": "Weekday",
                "color": "Complaints per sampled hour"
            },
            title="Sampled Complaint Demand per Sampled Hour"
        )

        heatmap_fig.update_xaxes(
            tickmode="linear",
            dtick=1
        )

        heatmap_fig.update_traces(
            hoverongaps=False,
            hovertemplate=(
                "Weekday: %{y}<br>"
                "Hour: %{x}:00<br>"
                "Complaints per sampled hour: "
                "%{z:.2f}<extra></extra>"
            )
        )

        st.plotly_chart(
            heatmap_fig,
            use_container_width=True
        )

        st.caption(
            f"Sampled hours in selected date range: "
            f"{len(exposure_df):,}. "
            "Blank cells indicate unsampled time periods."
        )


# Step 8.4.7.12 - Resolution Performance page
# Business Question: How often and how quickly do sampled complaints reach recorded closure?

elif selected_page == "Resolution Performance":

    st.subheader("Resolution Performance")
    st.caption("All results describe the selected sampled 2025 requests, using their creation dates.")

    try:
        status_df = load_selected_chart("status_distribution")
        closure_df = load_selected_chart("agency_closure")
        complaint_median_df = load_selected_chart("complaint_median")
        agency_median_df = load_selected_chart("agency_median")
        duration_df = load_selected_chart("resolution_durations")

    except Exception:
        st.error("Unable to retrieve resolution performance data. Please check the database connection.")
        st.stop()

    closure_tab, efficiency_tab, distribution_tab = st.tabs([
        "Closure Performance", "Resolution Efficiency", "Statistical Distribution"
    ])

    with closure_tab:
        st.caption(
            f"Recorded closures: {kpis['recorded_closed']:,} | "
            f"Without recorded closure: {kpis['no_recorded_closure']:,}"
        )

        status_col, closure_col = st.columns(2)
        with status_col:
            display_status_distribution(status_df)
        with closure_col:
            display_resolution_ranking(
                closure_df, "agency", "10 Lowest Agency Recorded Closure Rates",
                "closure_rate_pct", "#5084a5",
                "Minimum 100 total requests per agency. Rates use recorded closure dates.",
                "View agency closure data"
            )
        st.caption(
            "Recorded closure does not independently confirm successful service delivery. "
            "Agency comparisons depend on case mix and the time available for requests to close."
        )

    with efficiency_tab:
        display_resolution_ranking(
            complaint_median_df, "complaint_type", "10 Complaint Categories with Longest Median Durations",
            "median_hours", "#168a7c", "Minimum 100 valid resolution durations per complaint category.",
            "View complaint category duration data"
        )

        agency_col, benchmark_col = st.columns(2)
        with agency_col:
            display_resolution_ranking(
                agency_median_df, "agency", "10 Longest Agency Median Durations",
                "median_hours", "#5084a5", "Minimum 100 valid resolution durations per agency.",
                "View agency duration data"
            )
        with benchmark_col:
            display_prolonged_resolution(duration_df)

        st.caption(
            "Duration medians use non-missing, validated resolution hours. Requests without a valid "
            "duration are excluded from the median, so these rankings can be affected by incomplete "
            "closure records, ongoing requests and differences in case complexity. Median days = hours ÷ 24."
        )

    with distribution_tab:
        display_resolution_distribution(duration_df)


# Step 8.4.8.6 - Geographic Intelligence page
# Business Question: Where are sampled citizen complaints
# geographically concentrated?

elif selected_page == "Geographic Intelligence":

    st.subheader("Geographic Intelligence")

    try:

        coverage_df = load_selected_chart(
            "geographic_coverage"
        )

        hotspot_df = load_selected_chart(
            "geographic_hotspots"
        )

    except Exception:

        st.error(
            "Unable to retrieve geographic data."
        )

        st.stop()


    # Step 8.4.8.7 - Geographic coverage metrics

    total_geo_requests = int(
        coverage_df["total_requests"].sum()
    )

    valid_geo = int(
        coverage_df["valid_coordinates"].sum()
    )

    invalid_geo = int(
        coverage_df["invalid_coordinates"].sum()
    )

    coverage_pct = (
        100 * valid_geo / total_geo_requests
        if total_geo_requests > 0
        else None
    )


    geo_col1, geo_col2, geo_col3 = st.columns(3)

    geo_col1.metric(
        "Valid Geographic Records",
        f"{valid_geo:,}"
    )

    geo_col2.metric(
        "Missing or Invalid Coordinates",
        f"{invalid_geo:,}"
    )

    geo_col3.metric(
        "Geographic Coverage",
        format_kpi(coverage_pct, "%")
    )

    st.divider()


    # Step 8.4.8.8 - Visualize geographic concentration

    if hotspot_df.empty:

        st.info(
            "No valid geographic records are available "
            "for the selected filters."
        )

    else:

        hotspot_df = hotspot_df.copy()

        # Calculate geographic grid centers

        hotspot_df["latitude_center"] = (
            hotspot_df["latitude_grid"] + 0.005
        )

        hotspot_df["longitude_center"] = (
            hotspot_df["longitude_grid"] + 0.005
        )


        # Calculate percentage of valid geographic records

        hotspot_df["percentage"] = (
            100 * hotspot_df["total_requests"] / valid_geo
        )


        # Apply logarithmic color transformation

        hotspot_df["log_requests"] = (
            hotspot_df["total_requests"].map(log10)
        )


        geo_fig = px.scatter(
            hotspot_df,

            x="longitude_center",
            y="latitude_center",

            size="total_requests",
            color="log_requests",

            size_max=25,

            color_continuous_scale="YlOrRd",

            hover_data={
                "latitude_grid": ":.2f",
                "longitude_grid": ":.2f",
                "total_requests": ":,",
                "percentage": ":.2f",
                "log_requests": False
            },

            labels={
                "longitude_center": "Longitude",
                "latitude_center": "Latitude",
                "total_requests": "Complaint Requests",
                "percentage": "Geographic Complaint Share (%)",
                "log_requests": "Log10 complaint count"
            },

            title="NYC 311 Geographic Complaint Concentration"
        )

        geo_fig.update_layout(
            height=650
        )

        geo_fig.update_yaxes(
            scaleanchor="x",
            scaleratio=1.32
        )

        st.plotly_chart(
            geo_fig,
            use_container_width=True
        )

        st.caption(
            "Each marker represents a 0.01-degree geographic "
            "grid cell. Larger markers represent higher "
            "complaint counts. Color intensity uses a "
            "logarithmic transformation."
        )

                # Step 8.4.8.9 - Rank geographic complaint hotspots
        # Business Question: Which geographic grid cells
        # have the highest sampled complaint volumes?

        st.divider()

        st.subheader("Top 10 Geographic Hotspots")

        top_hotspots = hotspot_df.head(10).copy()

        top_hotspots["grid_location"] = (
            top_hotspots["latitude_grid"].map("{:.2f}".format)
            + ", "
            + top_hotspots["longitude_grid"].map("{:.2f}".format)
        )

        hotspot_fig = px.bar(
            top_hotspots,

            x="total_requests",
            y="grid_location",

            orientation="h",
            text="total_requests",

            color="total_requests",
            color_continuous_scale="YlOrRd",

            labels={
                "grid_location": "Latitude, Longitude",
                "total_requests": "Sampled Requests"
            },

            title="Top 10 Geographic Grid Cells by Complaint Volume"
        )

        hotspot_fig.update_yaxes(
            autorange="reversed"
        )

        hotspot_fig.update_traces(
            texttemplate="%{text:,}"
        )

        hotspot_fig.update_layout(
            height=500,
            coloraxis_showscale=False
        )

        st.plotly_chart(
            hotspot_fig,
            use_container_width=True
        )

        with st.expander("View geographic hotspot data"):

            st.dataframe(
                top_hotspots[[
                    "latitude_grid",
                    "longitude_grid",
                    "total_requests",
                    "percentage"
                ]].round(2),

                use_container_width=True,
                hide_index=True
            )

        
    # Step 8.4.8.10 - Borough geographic coverage
    # Business Question: How complete is geographic
    # information across boroughs?

    st.divider()

    st.subheader("Geographic Data Coverage by Borough")

    coverage_df = coverage_df.copy()

    coverage_df["coverage_pct"] = (
        100
        * coverage_df["valid_coordinates"]
        / coverage_df["total_requests"]
    )

    st.dataframe(
        coverage_df.round(2),

        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Geographic hotspots represent sampled complaint "
        "reporting concentration, not necessarily the "
        "severity of civic problems. Counts are not adjusted "
        "for population or reporting behaviour."
    )