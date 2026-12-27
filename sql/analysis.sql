-- ============================================================
-- Step 9.1.1 - UrbanPulse SQL Analytical Investigations
-- Project: NYC 311 Citizen Complaint Intelligence
-- Database: urban_pulse_db
-- Dataset: 2025 sampled complaint records
-- Purpose: Reproduce the mentor's 15 core investigations
-- ============================================================

USE urban_pulse_db;


-- ============================================================
-- TASK 01: Total Distinct Request Volume
-- Business Question:
-- How many unique citizen service requests are in the dataset?
-- Concept: COUNT and DISTINCT
-- ============================================================

SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT unique_key) AS total_requests
FROM service_requests;


-- ============================================================
-- TASK 02: Top 10 Complaint Categories
-- Business Question:
-- Which complaint categories generate the most requests?
-- Concept: Grouping, aggregation and percentage distribution
-- ============================================================

SELECT
    complaint_type,
    COUNT(*) AS requests,
    ROUND(
        100.0 * COUNT(*) /
        (SELECT COUNT(*) FROM service_requests),
        2
    ) AS percentage
FROM service_requests
GROUP BY complaint_type
ORDER BY requests DESC, complaint_type
LIMIT 10;


-- ============================================================
-- TASK 03: Agency Workload Distribution
-- Business Question:
-- Which agencies receive the largest complaint workloads?
-- Concept: Grouped aggregation and proportional analysis
-- ============================================================

SELECT
    agency,
    COUNT(*) AS requests,
    ROUND(
        100.0 * COUNT(*) /
        (SELECT COUNT(*) FROM service_requests),
        2
    ) AS percentage
FROM service_requests
GROUP BY agency
ORDER BY requests DESC, agency;


-- ============================================================
-- TASK 04: Complaint Volume by Borough
-- Business Question:
-- Which boroughs contribute the most sampled requests?
-- Concept: Geographic aggregation
-- Note: Counts are not adjusted for borough population.
-- ============================================================

SELECT
    borough,
    COUNT(*) AS requests,
    ROUND(
        100.0 * COUNT(*) /
        (SELECT COUNT(*) FROM service_requests),
        2
    ) AS percentage
FROM service_requests
GROUP BY borough
ORDER BY requests DESC, borough;


-- ============================================================
-- TASK 05: Monthly Complaint Trend
-- Business Question:
-- How does sampled complaint volume vary across months?
-- Concept: Temporal aggregation
-- Note: Counts represent sampled requests, not citywide totals.
-- ============================================================

SELECT
    created_year,
    created_month,
    COUNT(*) AS requests
FROM service_requests
GROUP BY created_year, created_month
ORDER BY created_year, created_month;


-- ============================================================
-- TASK 06: Weekday and Hourly Complaint Demand
-- Business Question:
-- Which weekday-hour combinations contain more complaints
-- within the sampled dataset?
-- Concept: Multidimensional temporal grouping
-- Note: These are raw counts. Exposure-adjusted demand is
-- calculated separately in Python using sampled time intervals.
-- ============================================================

SELECT
    created_weekday,
    created_hour,
    COUNT(*) AS requests
FROM service_requests
GROUP BY created_weekday, created_hour
ORDER BY
    MIN(WEEKDAY(created_date)),
    created_hour;


-- ============================================================
-- TASK 07: Complaint Status Distribution
-- Business Question:
-- How are service requests distributed across recorded statuses?
-- Concept: Categorical frequency distribution
-- Note: Status labels are distinct from recorded closure dates.
-- ============================================================

SELECT
    status,
    COUNT(*) AS requests,
    ROUND(
        100.0 * COUNT(*) /
        (SELECT COUNT(*) FROM service_requests),
        2
    ) AS percentage
FROM service_requests
GROUP BY status
ORDER BY requests DESC, status;


-- ============================================================
-- TASK 08: Descriptive Resolution Statistics
-- Business Question:
-- What is the typical resolution duration, and how widely
-- do valid resolution durations vary?
-- Concept: Central tendency and dispersion
-- ============================================================

-- 08A: Mean, spread and sample size

SELECT
    COUNT(resolution_hours) AS valid_records,
    ROUND(AVG(resolution_hours), 2) AS mean_hours,
    ROUND(STDDEV_SAMP(resolution_hours), 2) AS std_hours,
    ROUND(VAR_SAMP(resolution_hours), 2) AS variance,
    ROUND(MIN(resolution_hours), 2) AS min_hours,
    ROUND(MAX(resolution_hours), 2) AS max_hours,
    ROUND(
        MAX(resolution_hours) - MIN(resolution_hours),
        2
    ) AS range_hours
FROM service_requests;


-- 08B: Exact median resolution duration

WITH ranked AS (
    SELECT
        resolution_hours,
        ROW_NUMBER() OVER (
            ORDER BY resolution_hours, unique_key
        ) AS rn,
        COUNT(*) OVER () AS total
    FROM service_requests
    WHERE resolution_hours IS NOT NULL
)

SELECT
    ROUND(AVG(resolution_hours), 2) AS median_hours
FROM ranked
WHERE rn IN (
    FLOOR((total + 1) / 2),
    CEIL((total + 1) / 2)
);


-- 08C: Most frequently recorded resolution duration

SELECT
    resolution_hours AS mode_hours,
    COUNT(*) AS frequency
FROM service_requests
WHERE resolution_hours IS NOT NULL
GROUP BY resolution_hours
ORDER BY frequency DESC, mode_hours
LIMIT 1;


-- ============================================================
-- TASK 09: Median Resolution by Complaint Category
-- Business Question:
-- Which complaint categories typically take longer to close?
-- Concept: Group-wise median using window functions
-- Eligibility: At least 100 valid resolution durations
-- ============================================================

WITH ranked AS (
    SELECT
        complaint_type,
        resolution_hours,
        ROW_NUMBER() OVER (
            PARTITION BY complaint_type
            ORDER BY resolution_hours, unique_key
        ) AS rn,
        COUNT(*) OVER (
            PARTITION BY complaint_type
        ) AS total
    FROM service_requests
    WHERE resolution_hours IS NOT NULL
)

SELECT
    complaint_type,
    MAX(total) AS valid_durations,
    ROUND(AVG(resolution_hours), 2) AS median_hours,
    ROUND(AVG(resolution_hours) / 24, 2) AS median_days
FROM ranked
WHERE
    total >= 100
    AND rn IN (
        FLOOR((total + 1) / 2),
        CEIL((total + 1) / 2)
    )
GROUP BY complaint_type
ORDER BY
    AVG(resolution_hours) DESC,
    complaint_type
LIMIT 10;


-- ============================================================
-- TASK 10: Median Resolution by Agency
-- Business Question:
-- Which agencies have longer typical recorded resolution times?
-- Concept: Partitioned median calculation
-- Eligibility: At least 100 valid resolution durations
-- Note: Differences may reflect complaint case complexity.
-- ============================================================

WITH ranked AS (
    SELECT
        agency,
        resolution_hours,
        ROW_NUMBER() OVER (
            PARTITION BY agency
            ORDER BY resolution_hours, unique_key
        ) AS rn,
        COUNT(*) OVER (
            PARTITION BY agency
        ) AS total
    FROM service_requests
    WHERE resolution_hours IS NOT NULL
)

SELECT
    agency,
    MAX(total) AS valid_durations,
    ROUND(AVG(resolution_hours), 2) AS median_hours,
    ROUND(AVG(resolution_hours) / 24, 2) AS median_days
FROM ranked
WHERE
    total >= 100
    AND rn IN (
        FLOOR((total + 1) / 2),
        CEIL((total + 1) / 2)
    )
GROUP BY agency
ORDER BY
    AVG(resolution_hours) DESC,
    agency
LIMIT 10;


-- ============================================================
-- TASK 11: IQR-Based Outlier Investigation
-- Business Question:
-- How many resolution durations are unusually long or short?
-- Concept: Quartiles, interpolation and IQR
-- Note: Outliers are flagged for investigation, not deleted.
-- ============================================================

WITH ranked AS (
    SELECT
        resolution_hours,
        ROW_NUMBER() OVER (
            ORDER BY resolution_hours, unique_key
        ) AS rn,
        COUNT(*) OVER () AS n
    FROM service_requests
    WHERE resolution_hours IS NOT NULL
),

percentiles AS (
    SELECT 0.25 AS p
    UNION ALL
    SELECT 0.75 AS p
),

positions AS (
    SELECT
        r.resolution_hours,
        r.rn,
        p.p,
        1 + (r.n - 1) * p.p AS pos
    FROM ranked AS r
    CROSS JOIN percentiles AS p
),

quantiles AS (
    SELECT
        p,
        MAX(
            CASE WHEN rn = FLOOR(pos)
            THEN resolution_hours END
        )
        +
        MAX(pos - FLOOR(pos)) *
        (
            MAX(
                CASE WHEN rn = CEIL(pos)
                THEN resolution_hours END
            )
            -
            MAX(
                CASE WHEN rn = FLOOR(pos)
                THEN resolution_hours END
            )
        ) AS quantile_value
    FROM positions
    GROUP BY p
),

quartiles AS (
    SELECT
        MAX(
            CASE WHEN p = 0.25
            THEN quantile_value END
        ) AS q1,
        MAX(
            CASE WHEN p = 0.75
            THEN quantile_value END
        ) AS q3
    FROM quantiles
),

bounds AS (
    SELECT
        q1,
        q3,
        q3 - q1 AS iqr,
        q1 - 1.5 * (q3 - q1) AS lower_bound,
        q3 + 1.5 * (q3 - q1) AS upper_bound
    FROM quartiles
)

SELECT
    ROUND(MAX(b.q1), 2) AS q1,
    ROUND(MAX(b.q3), 2) AS q3,
    ROUND(MAX(b.iqr), 2) AS iqr,
    ROUND(MAX(b.lower_bound), 2) AS lower_bound,
    ROUND(MAX(b.upper_bound), 2) AS upper_bound,

    COUNT(*) AS valid_records,

    SUM(
        CASE
            WHEN s.resolution_hours < b.lower_bound
              OR s.resolution_hours > b.upper_bound
            THEN 1 ELSE 0
        END
    ) AS outlier_count,

    ROUND(
        100.0 * SUM(
            CASE
                WHEN s.resolution_hours < b.lower_bound
                  OR s.resolution_hours > b.upper_bound
                THEN 1 ELSE 0
            END
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS outlier_percentage

FROM service_requests AS s
CROSS JOIN bounds AS b
WHERE s.resolution_hours IS NOT NULL;


-- ============================================================
-- TASK 12: Resolution-Time Skewness and Kurtosis
-- Business Question:
-- Is the resolution-time distribution symmetric or skewed?
-- Concept: Distribution shape and standardized moments
-- ============================================================

WITH stats AS (
    SELECT
        COUNT(resolution_hours) AS n,
        AVG(resolution_hours) AS mean_hours,
        STDDEV_POP(resolution_hours) AS std_hours
    FROM service_requests
),

moments AS (
    SELECT
        MAX(t.n) AS n,

        AVG(
            POWER(
                (s.resolution_hours - t.mean_hours) /
                NULLIF(t.std_hours, 0),
                3
            )
        ) AS g1,

        AVG(
            POWER(
                (s.resolution_hours - t.mean_hours) /
                NULLIF(t.std_hours, 0),
                4
            )
        ) - 3 AS g2

    FROM service_requests AS s
    CROSS JOIN stats AS t
    WHERE s.resolution_hours IS NOT NULL
)

SELECT
    n AS valid_records,

    CASE WHEN n > 2 THEN
        ROUND(
            SQRT(n * (n - 1)) /
            (n - 2) * g1,
            2
        )
    END AS skewness,

    CASE WHEN n > 3 THEN
        ROUND(
            (n - 1) /
            ((n - 2) * (n - 3)) *
            ((n + 1) * g2 + 6),
            2
        )
    END AS excess_kurtosis

FROM moments;


-- ============================================================
-- TASK 13: Geographic Complaint Concentration
-- Business Question:
-- Where are sampled complaints geographically concentrated?
-- Concept: Coordinate validation and spatial grid aggregation
-- ============================================================

-- 13A: Geographic data coverage

SELECT
    COUNT(*) AS total_requests,

    SUM(
        CASE WHEN has_valid_coordinates = 1
        THEN 1 ELSE 0 END
    ) AS valid_coordinates,

    SUM(
        CASE WHEN has_valid_coordinates = 1
        THEN 0 ELSE 1 END
    ) AS invalid_coordinates,

    ROUND(
        100.0 * SUM(
            CASE WHEN has_valid_coordinates = 1
            THEN 1 ELSE 0 END
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS geographic_coverage_pct

FROM service_requests;


-- 13B: Top 10 geographic grid cells

SELECT
    FLOOR(latitude * 100) / 100 AS latitude_grid,
    FLOOR(longitude * 100) / 100 AS longitude_grid,
    COUNT(*) AS total_requests
FROM service_requests
WHERE has_valid_coordinates = 1
GROUP BY latitude_grid, longitude_grid
ORDER BY
    total_requests DESC,
    latitude_grid,
    longitude_grid
LIMIT 10;


-- ============================================================
-- TASK 14: Recorded Closure Rate by Agency
-- Business Question:
-- Which agencies have lower recorded closure rates?
-- Concept: Conditional aggregation
-- Eligibility: Minimum 100 total requests per agency
-- Note: Closure is defined by the presence of a closure date.
-- ============================================================

SELECT
    agency,
    COUNT(*) AS total_requests,

    SUM(
        CASE WHEN is_closed = 1
        THEN 1 ELSE 0 END
    ) AS recorded_closed,

    SUM(
        CASE WHEN is_closed = 1
        THEN 0 ELSE 1 END
    ) AS no_recorded_closure,

    ROUND(
        100.0 * SUM(
            CASE WHEN is_closed = 1
            THEN 1 ELSE 0 END
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS closure_rate_pct

FROM service_requests

GROUP BY agency

HAVING COUNT(*) >= 100

ORDER BY
    SUM(is_closed) / COUNT(*) ASC,
    agency ASC

LIMIT 10;


-- ============================================================
-- TASK 15: High-Volume and Long-Resolution Categories
-- Business Question:
-- Which complaint categories may require additional attention
-- because of high request volume and long resolution times?
--
-- Analytical Rules:
-- 1. Minimum 100 valid resolution durations
-- 2. Request volume >= Q3 of eligible category volumes
-- 3. Median resolution duration > 72 hours
--
-- Note: This is an analytical priority classification,
-- not an official emergency or service-level classification.
-- ============================================================

WITH category_counts AS (
    SELECT
        complaint_type,
        COUNT(*) AS total_requests
    FROM service_requests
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

    FROM service_requests
    WHERE resolution_hours IS NOT NULL
),

category_medians AS (
    SELECT
        complaint_type,
        MAX(valid_durations) AS valid_durations,
        AVG(resolution_hours) AS median_hours

    FROM ranked_durations

    WHERE
        valid_durations >= 100
        AND rn IN (
            FLOOR((valid_durations + 1) / 2),
            CEIL((valid_durations + 1) / 2)
        )

    GROUP BY complaint_type
),

eligible_categories AS (
    SELECT
        c.complaint_type,
        c.total_requests,
        m.valid_durations,
        m.median_hours

    FROM category_counts AS c
    INNER JOIN category_medians AS m
        ON c.complaint_type = m.complaint_type
),

ranked_volumes AS (
    SELECT
        total_requests,

        ROW_NUMBER() OVER (
            ORDER BY total_requests, complaint_type
        ) AS rn,

        COUNT(*) OVER () AS n

    FROM eligible_categories
),

volume_positions AS (
    SELECT
        total_requests,
        rn,
        1 + (n - 1) * 0.75 AS pos
    FROM ranked_volumes
),

volume_threshold AS (
    SELECT
        MAX(
            CASE WHEN rn = FLOOR(pos)
            THEN total_requests END
        )
        +
        MAX(pos - FLOOR(pos)) *
        (
            MAX(
                CASE WHEN rn = CEIL(pos)
                THEN total_requests END
            )
            -
            MAX(
                CASE WHEN rn = FLOOR(pos)
                THEN total_requests END
            )
        ) AS high_volume_threshold

    FROM volume_positions
)

SELECT
    e.complaint_type,
    e.total_requests,
    e.valid_durations,
    ROUND(e.median_hours, 2) AS median_hours,
    ROUND(e.median_hours / 24, 2) AS median_days,
    ROUND(v.high_volume_threshold, 2) AS volume_threshold,
    1 AS is_high_priority

FROM eligible_categories AS e
CROSS JOIN volume_threshold AS v

WHERE
    e.total_requests >= v.high_volume_threshold
    AND e.median_hours > 72

ORDER BY
    e.total_requests DESC,
    e.complaint_type;


-- ============================================================
-- End of 15 Core SQL Analytical Investigations
-- ============================================================