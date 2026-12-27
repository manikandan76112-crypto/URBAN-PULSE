# UrbanPulse — Data Cleaning and Validation Log

## 1. Project Overview

Project: UrbanPulse — NYC 311 Citizen Complaint Intelligence
and Resolution Analytics

Data Source: NYC Open Data

Source URL:
https://data.cityofnewyork.us/d/erm2-nwe9

Dataset Period: 2025

Sampling Method:
One four-hour interval selected per month and hour band,
followed by random sampling of individual records.

Random Seed: 42

## 2. Dataset Overview

| Metric | Raw Dataset | Cleaned Dataset |
|---|---:|---:|
| Total Records | 100,000 | 100,000 |
| Total Columns | 25 | 39 |
| Derived Columns | 0 | 14 |
| Duplicate Complaint IDs | 0 | 0 |
| Missing Complaint IDs | 0 | 0 |
| Records Removed | 0 | 0 |

All 100,000 sampled records were retained.

## 3. Data Extraction Validation

| Validation Check | Result |
|---|---:|
| Selected Sampling Intervals | 72 |
| Duration per Interval | 4 Hours |
| Nominal Sampled Hours | 288 |
| Extracted Candidate Records | 116,417 |
| Unique Candidate Complaint IDs | 116,417 |
| Duplicate Candidate IDs | 0 |
| Invalid Candidate Creation Dates | 0 |
| Records Outside Selected Intervals | 0 |
| Final Sample Size | 100,000 |
| Months Covered | 12 |

The final sample was generated using random seed 42.

The extraction pipeline was subsequently reconstructed
using the 72 saved checkpoints.

All reconstructed raw CSV values matched the original file.

No additional API requests were required during the
offline reproducibility verification.

## 4. Missing-Value Investigation

### Identified Issues

| Column | Missingness |
|---|---:|
| due_date | Approximately 99.59% |
| facility_type | Approximately 92.76% |
| descriptor_2 | Approximately 55.81% |
| location_type | Approximately 11.52% |
| closed_date | 1,395 records |
| latitude | 1,402 records |
| longitude | 1,402 records |

Exact field-level missing counts and percentages are
available in reports/data_dictionary.csv.

### Treatment Strategy

Meaningful missing values were retained.

Missing closure dates were not replaced because doing so
would create artificial closure information.

Missing coordinates were not imputed because estimated
locations could create misleading geographic hotspots.

Sparse descriptive fields were retained because their
absence may depend on the type of complaint.

Literal recorded values such as N/A were distinguished
from empty CSV fields.

## 5. Data Type Conversion

| Field Group | Transformation |
|---|---|
| Date fields | Converted to datetime |
| Latitude and longitude | Converted to numeric |
| Complaint identifier | Preserved as text |
| ZIP code | Preserved as text |
| Categorical descriptions | Retained as text |
| Derived Boolean flags | Preserved as Boolean indicators |
| Resolution duration | Converted to numerical hours |
| Temporal grouping fields | Derived from creation timestamp |

Date parsing and numeric conversion were validated.

Preserving identifiers as text prevents accidental
numerical transformations and loss of leading zeros.

## 6. Text Cleaning and Category Normalization

Text fields were inspected for leading and trailing
whitespace.

One whitespace modification was identified in the
resolution_description field.

Known complaint category variants were normalized:

| Original Variants | Standardized Category | Combined Count |
|---|---|---:|
| Elevator and ELEVATOR | Elevator | 667 |
| Plumbing and PLUMBING | Plumbing | 1,950 |

Unique complaint categories decreased from 167 to 165.

Normalization was limited to identified equivalent
categories rather than applying unrestricted text changes.

## 7. Duplicate and Identifier Validation

| Validation Check | Result |
|---|---:|
| Complete Duplicate Rows | 0 |
| Duplicate Complaint IDs | 0 |
| Missing Complaint IDs | 0 |
| Unique Complaint IDs | 100,000 |

No duplicate removal was necessary.

The unique_key field is used as the primary key
in the MySQL database.

## 8. Date Consistency Investigation

| Data Quality Issue | Affected Records |
|---|---:|
| Closure Before Creation | 35 |
| Deadline Before Creation | 0 |
| Resolution Update Before Creation | 1,303 |
| Records with at Least One Date Issue | 1,303 |

Individual date-quality flags were created.

The combined count represents distinct affected records,
not the sum of individual issue counts.

Invalid dates were not silently corrected.

The 35 negative resolution durations were excluded
from duration calculations while their complaint
records were retained.

## 9. Recorded Closure Validation

Two separate measures were examined:

- Recorded status labels.
- Presence of a recorded closure date.

| Metric | Records |
|---|---:|
| Status Label: Closed | 98,649 |
| Recorded Closure Date Present | 98,605 |
| No Recorded Closure Date | 1,395 |
| Closed Status Without Closure Date | 167 |
| Non-Closed Status With Closure Date | 123 |
| Total Status and Closure-Date Mismatches | 290 |

For the project, is_closed is defined by the presence
of a recorded closure date.

Recorded closure does not establish service quality
or citizen satisfaction.

Status and closure-date disagreements are retained
and identified using a dedicated mismatch flag.

## 10. Geographic Data Validation

| Metric | Result |
|---|---:|
| Total Requests | 100,000 |
| Valid Coordinate Pairs | 98,598 |
| Missing Coordinate Pairs | 1,402 |
| Coordinates Outside Global Bounds | 0 |
| Coordinates Outside Broad NYC Bounds | 0 |
| Geographic Coverage | 98.598% |

Coordinate pairs were checked for completeness,
global coordinate validity and broad NYC bounds.

Broad NYC validation bounds:

Latitude: 40.4 to 41.0
Longitude: -74.4 to -73.6

These approximate geographic bounds are not exact
administrative boundaries.

Only records with valid coordinate pairs were used
in coordinate-based geographic visualization.

## 11. Feature Engineering

Fourteen derived fields were created.

### Date Quality Indicators

- closure_before_creation
- deadline_before_creation
- update_before_creation
- date_quality_issue

### Geographic Quality Indicator

- has_valid_coordinates

### Closure Indicators

- is_closed
- closure_status_mismatch

### Resolution Measures

- resolution_hours
- over_72_hours

### Temporal Features

- created_year
- created_month
- created_month_name
- created_weekday
- created_hour

Definitions, transformations and analytical uses
are documented in the data dictionary.

## 12. Resolution Duration Validation

Resolution duration was calculated as the elapsed
time between creation and recorded closure in hours.

Missing or negative durations were excluded
from resolution-duration calculations.

| Metric | Records |
|---|---:|
| Total Requests | 100,000 |
| Valid Resolution Durations | 98,570 |
| Unavailable or Invalid Durations | 1,430 |
| Missing Closure Dates | 1,395 |
| Negative Durations | 35 |
| Zero-Hour Durations | 1,661 |
| Durations Exceeding 72 Hours | 23,742 |
| Durations Within 72 Hours | 74,828 |

Zero-hour durations were retained because they
may represent immediate recorded closure.

Percentage of valid durations exceeding 72 hours:

23,742 / 98,570 × 100 = approximately 24.09%

The 72-hour threshold is an illustrative analytical
benchmark, not an official service-level agreement.

## 13. Outlier Investigation

The interquartile range method was applied
to valid resolution durations.

| Metric | Value |
|---|---:|
| First Quartile | Approximately 1.00 hours |
| Third Quartile | 68.53 hours |
| Interquartile Range | 67.54 hours |
| Lower Bound | -100.31 hours |
| Upper Bound | 169.84 hours |
| Identified Outliers | 15,547 |
| Outlier Percentage | 15.77% |

Outliers were investigated rather than automatically
deleted.

### Sensitivity Analysis

| Statistic | All Valid Durations | Excluding IQR Outliers |
|---|---:|---:|
| Mean Resolution Hours | 243.18 | 21.23 |
| Median Resolution Hours | 6.38 | 3.00 |
| Standard Deviation | 928.62 | 35.32 |
| Skewness | 6.69 | 2.15 |

The sensitivity analysis demonstrates the influence
of unusually long service durations.

The original valid durations were retained in the
final dataset because long service requests may
represent legitimate operational conditions.

The IQR outlier indicator was used during EDA
and was not added to the published 39-column dataset.

## 14. MySQL Loading and Validation

Database: urban_pulse_db

Published Table: service_requests

Loading Method:
Validated batch insertion into a staging table,
followed by validation and atomic publication.

### CSV and MySQL Reconciliation

| Validation Metric | CSV | MySQL | Result |
|---|---:|---:|---|
| Total Records | 100,000 | 100,000 | Passed |
| Unique Requests | 100,000 | 100,000 | Passed |
| Recorded Closed | 98,605 | 98,605 | Passed |
| Valid Durations | 98,570 | 98,570 | Passed |
| Over 72 Hours | 23,742 | 23,742 | Passed |
| Valid Coordinates | 98,598 | 98,598 | Passed |

The complete sets of complaint identifiers matched.

An additional deterministic sample of 20 records
was compared between the cleaned CSV and published
MySQL data.

All sampled record checks passed.

## 15. Pipeline Reproducibility

| Component | Verification Status |
|---|---|
| API Extraction Script | Offline Reconstruction Passed |
| Original Raw CSV | All Values Matched |
| Pre-Loading Validation | Passed |
| Published Database Validation | Passed |
| Sample Record Validation | Passed |
| Fifteen SQL Investigations | Executed Successfully |
| Revised Database Retry Logic | Failure Test Pending |
| Revised Repeatable Publication | Live Refresh Test Pending |

The current published dataset was not overwritten
during these verification activities.

## 16. Final Data Quality Summary

The final analysis-ready dataset contains:

- 100,000 unique service requests.
- 25 original source fields.
- 14 engineered features.
- 39 total columns.
- 98,570 valid resolution durations.
- 98,598 valid geographic coordinate pairs.

All sampled complaint records were retained.

Meaningful missing values and data-quality
inconsistencies were documented rather than
artificially corrected.

## 17. Limitations

- The dataset represents sampled complaints,
  not complete citywide complaint activity.
- Sampling covers selected time intervals.
- Weekday and hourly sampling exposure is uneven.
- Recorded closure is not equivalent to citizen satisfaction.
- Missing geographic information limits location analysis.
- The 72-hour threshold is a project-defined benchmark.
- Agency performance comparisons may reflect different
  complaint types and case complexity.
- A future live extraction may differ because the
  source dataset is updated over time.

## Conclusion

The dataset has been cleaned, feature-engineered,
validated and stored in MySQL.

The preparation workflow emphasizes data integrity,
reproducibility, transparency and responsible
statistical interpretation.