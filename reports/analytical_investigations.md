# UrbanPulse — Analytical Investigations Report

## Project Overview

Project: NYC 311 Citizen Complaint Intelligence
and Resolution Analytics

Source: NYC Open Data

Dataset: 100,000 sampled service requests created in 2025.

Analysis Tools: Python, Pandas, MySQL, Plotly and Streamlit.

Supporting Files:

- notebooks/03_EDA.ipynb
- sql/analysis.sql
- dashboard/app.py
- reports/figures/

This report documents the 15 core analytical investigations
specified in the mentor's project reference.

All request counts refer to the sampled dataset,
not complete citywide complaint activity.


## Investigation 01 — Total Distinct Request Volume

Business Question:
How many unique service requests are available for analysis?

Method:
Count total rows and distinct complaint identifiers.

Sample Size:
100,000 records.

Results:

| Metric | Count |
|---|---:|
| Total Records | 100,000 |
| Unique Requests | 100,000 |
| Duplicate Complaint IDs | 0 |

Visualization:
Total Requests KPI in the Streamlit Executive Overview.

Observation:
Every sampled record represents a unique complaint ID.

Business Interpretation:
The validated dataset provides a reliable foundation
for complaint-volume analysis.

Limitation:
The dataset is a sample of requests, not the complete
NYC 311 population.


## Investigation 02 — Top 10 Complaint Categories

Business Question:
Which complaint categories generate the highest demand?

Method:
Group requests by complaint type, calculate counts
and rank the ten largest categories.

Sample Size:
100,000 records.

Results:

| Complaint Category | Requests |
|---|---:|
| Illegal Parking | 16,479 |
| Noise - Residential | 13,087 |
| HEAT/HOT WATER | 7,405 |
| Blocked Driveway | 4,846 |
| Noise - Street/Sidewalk | 4,691 |
| UNSANITARY CONDITION | 3,253 |
| Street Condition | 1,975 |
| Plumbing | 1,950 |
| Abandoned Vehicle | 1,862 |
| Water System | 1,823 |

Visualization:
Top 10 complaint category bar chart in the EDA notebook
and complaint-demand dashboard.

Observation:
Illegal Parking contributes 16.48% of sampled requests,
followed by residential noise at 13.09%.

Business Interpretation:
Parking and noise complaints represent important areas
for reviewing service demand and workload.

Limitation:
Higher complaint volume does not necessarily indicate
greater severity.


## Investigation 03 — Agency Workload Distribution

Business Question:
Which agencies receive the largest complaint workloads?

Method:
Group requests by responding agency and calculate
their counts and percentage shares.

Sample Size:
100,000 records across 15 agencies.

Results:

| Agency | Requests | Share |
|---|---:|---:|
| NYPD | 48,245 | 48.25% |
| HPD | 20,123 | 20.12% |
| DSNY | 8,813 | 8.81% |
| DOT | 5,914 | 5.91% |
| DEP | 5,164 | 5.16% |

Visualization:
Agency workload distribution bar chart.

Observation:
NYPD and HPD together account for 68.37%
of the sampled requests.

Business Interpretation:
These agencies represent substantial portions of the
recorded workload and may benefit from targeted
workload assessment.

Limitation:
Request counts do not measure the effort or resources
required to resolve each complaint.


## Investigation 04 — Complaint Volume by Borough

Business Question:
Which boroughs contribute the highest sampled demand?

Method:
Group requests by borough and calculate counts.

Sample Size:
100,000 records.

Results:

| Borough | Requests |
|---|---:|
| Brooklyn | 29,295 |
| Queens | 24,090 |
| Bronx | 23,006 |
| Manhattan | 19,897 |
| Staten Island | 3,635 |
| Unspecified | 77 |

Visualization:
Borough complaint-volume bar chart.

Observation:
Brooklyn has the largest number of sampled requests,
representing 29.30% of the dataset.

Business Interpretation:
Geographic workload distribution can support
location-specific service planning.

Limitation:
Counts are not adjusted for borough population,
geographic area or reporting behavior.


## Investigation 05 — Monthly Complaint Trend

Business Question:
How does sampled complaint demand vary across months?

Method:
Group requests by creation year and month.

Sample Size:
100,000 records covering all 12 months.

Results:

| Month | Requests |
|---|---:|
| January | 8,090 |
| February | 7,700 |
| March | 8,529 |
| April | 8,466 |
| May | 8,704 |
| June | 8,624 |
| July | 8,921 |
| August | 7,976 |
| September | 8,496 |
| October | 8,388 |
| November | 7,941 |
| December | 8,165 |

Visualization:
Monthly complaint-volume line chart.

Observation:
July has the highest sampled count, while February
has the lowest.

Business Interpretation:
The observed variation provides a starting point
for investigating temporal workload differences.

Limitation:
The selected intervals represent sampled periods.
One sampled year cannot establish recurring seasonality
or year-over-year growth.


## Investigation 06 — Weekday and Hourly Demand

Business Question:
Which weekday and hourly periods show higher demand?

Method:
Group requests by weekday and creation hour.

Because sampling exposure is uneven, Python EDA also
divides complaint counts by the number of sampled hours
for each weekday-hour combination.

Sample Size:
100,000 requests across 288 nominal sampled hours.

Results:

| Metric | Result |
|---|---:|
| Selected Time Intervals | 72 |
| Nominal Sampled Hours | 288 |
| Possible Weekday-Hour Combinations | 168 |
| Observed Weekday-Hour Combinations | 148 |

Visualization:
Exposure-adjusted weekday-hour heatmap.

Observation:
Higher demand is visible in some Monday morning
and Saturday late-evening periods.

Business Interpretation:
The observed temporal patterns can inform further
investigation of staffing and scheduling requirements.

Limitation:
Unequal sampling exposure makes raw hourly counts
unsuitable for direct comparison.

Unsampled periods cannot be interpreted as having
zero complaint demand.


## Investigation 07 — Recorded Request Status

Business Question:
How are requests distributed across recorded statuses?

Method:
Group requests by their recorded status labels.

Sample Size:
100,000 records.

Results:

| Recorded Status | Requests |
|---|---:|
| Closed | 98,649 |
| In Progress | 998 |
| Open | 134 |
| Pending | 121 |
| Assigned | 83 |
| Started | 11 |
| Unspecified | 4 |

Visualization:
Request status distribution bar chart.

Observation:
Closed is the dominant recorded status, accounting
for 98.65% of sampled requests.

Business Interpretation:
Most sampled requests have a recorded Closed status.

Limitation:
Recorded status and closure-date availability are
different measures.

A total of 290 records contain disagreements between
the status label and closure-date indicator.


## Investigation 08 — Resolution Duration Statistics

Business Question:
What is the typical recorded resolution duration,
and how widely do durations vary?

Method:
Calculate descriptive statistics using valid
non-negative resolution durations.

Sample Size:
98,570 valid resolution durations.

Results:

| Statistic | Value |
|---|---:|
| Mean | 243.18 hours |
| Median | 6.38 hours |
| Mode | 0 hours |
| Minimum | 0 hours |
| Maximum | 15,495.51 hours |
| Range | 15,495.51 hours |
| Standard Deviation | 928.62 hours |
| Sample Variance | 862,328.42 hours squared |
| First Quartile | Approximately 1.00 hours |
| Third Quartile | 68.53 hours |

Visualization:
Resolution-duration histogram and descriptive
statistics table.

Observation:
The mean is approximately 38 times the median,
indicating the influence of long-duration requests.

Business Interpretation:
The median provides a more representative measure
of the central resolution experience.

Limitation:
Recorded closure duration may differ from actual
service completion or citizen satisfaction.


## Investigation 09 — Median Resolution by Category

Business Question:
Which complaint categories typically require
longer recorded resolution durations?

Method:
Calculate the median valid resolution duration
for each eligible complaint category.

Eligibility:
At least 100 valid resolution durations.

Sample Size:
98,570 valid durations considered before filtering
categories for eligibility.

Results:

| Complaint Category | Valid Durations | Median Days |
|---|---:|---:|
| Noise - Helicopter | 357 | 335.22 |
| Taxi Complaint | 183 | 148.69 |
| Root/Sewer/Sidewalk Condition | 189 | 101.89 |
| For Hire Vehicle Complaint | 507 | 98.45 |
| Building/Use | 541 | 72.92 |

Visualization:
Median resolution duration by complaint category
horizontal bar chart.

Observation:
Noise - Helicopter has the longest median duration
among eligible categories.

Business Interpretation:
These categories may warrant investigation of their
resolution procedures and operational dependencies.

Limitation:
Long durations may reflect case complexity,
agency procedures or administrative closure practices.


## Investigation 10 — Median Resolution by Agency

Business Question:
Which agencies have longer typical recorded
resolution durations?

Method:
Calculate agency-level median valid resolution hours.

Eligibility:
At least 100 valid resolution durations.

Results:

| Agency | Valid Durations | Median Days |
|---|---:|---:|
| EDC | 357 | 335.22 |
| TLC | 873 | 67.71 |
| DOB | 2,805 | 11.38 |
| DPR | 2,575 | 9.16 |
| DCWP | 514 | 5.95 |

Visualization:
Median resolution duration by agency bar chart.

Observation:
EDC and TLC show notably longer median
recorded resolution durations.

Business Interpretation:
The results identify agencies for further
case-mix and resolution-process investigation.

Limitation:
Agency medians are not direct measures of operational
efficiency because agencies handle different categories
and levels of complaint complexity.


## Investigation 11 — IQR Outlier Investigation

Business Question:
How many resolution durations fall outside
the conventional IQR boundaries?

Method:
Calculate the first and third quartiles and use
the 1.5 × IQR outlier rule.

Sample Size:
98,570 valid resolution durations.

Results:

| Metric | Value |
|---|---:|
| Q1 | Approximately 1.00 hours |
| Q3 | 68.53 hours |
| IQR | 67.54 hours |
| Lower Boundary | -100.31 hours |
| Upper Boundary | 169.84 hours |
| Outlier Count | 15,547 |
| Outlier Percentage | 15.77% |

Visualization:
Resolution-duration box plot.

Observation:
A substantial proportion of valid durations exceed
the upper IQR boundary.

Business Interpretation:
Long-duration cases represent an important group
for further operational review.

Limitation:
Statistical outliers are not necessarily errors.
Legitimate long-duration complaints were retained.


## Investigation 12 — Resolution Distribution Shape

Business Question:
Is the distribution of valid resolution durations
symmetric or skewed?

Method:
Calculate sample skewness and excess kurtosis,
supported by distribution visualizations.

Sample Size:
98,570 valid resolution durations.

Results:

| Metric | Value |
|---|---:|
| Skewness | 6.69 |
| Excess Kurtosis | 53.59 |
| Mean | 243.18 hours |
| Median | 6.38 hours |

Visualization:
Full distribution and percentile-focused
resolution-duration histograms.

Observation:
The distribution is strongly right-skewed and
contains a heavy upper tail.

Business Interpretation:
Median and percentile-based measures are more useful
than relying exclusively on average resolution time.

Limitation:
Distribution statistics describe the recorded data;
they do not explain the causes of service delays.


## Investigation 13 — Geographic Concentration

Business Question:
Where are sampled complaints geographically concentrated?

Method:
Validate geographic coordinates and aggregate
usable coordinates into spatial cells.

Python EDA uses geographic hexbin visualization.

SQL groups locations into 0.01-degree grid cells.

Sample Size:
98,598 requests with valid coordinate pairs.

Results:

| Metric | Value |
|---|---:|
| Valid Coordinates | 98,598 |
| Invalid or Missing Coordinates | 1,402 |
| Geographic Coverage | 98.60% |
| Highest-Volume SQL Grid Cell | 40.89, -73.87 |
| Requests in Highest-Volume Cell | 3,819 |
| Requests in Second-Highest Cell | 836 |

Visualization:
Geographic hexbin plot in Python EDA, interactive
geographic concentration map in Streamlit,
and geographic hotspot ranking.

Observation:
Certain spatial cells contain substantially more
sampled complaints than surrounding areas.

Business Interpretation:
Geographic concentrations can support investigation
of recurring local service demand.

Limitation:
High concentration could reflect reporting patterns,
population differences or commonly assigned coordinates.

Geographic complaint density is not a direct measure
of neighborhood safety or problem severity.


## Investigation 14 — Recorded Closure Rates

Business Question:
Which agencies have lower recorded closure rates?

Method:
Divide requests with recorded closure dates by
total requests within each agency.

Sample Size:
100,000 requests.

Overall Results:

| Metric | Value |
|---|---:|
| Recorded Closures | 98,605 |
| No Recorded Closure | 1,395 |
| Recorded Closure Rate | 98.605% |

Selected Agency Results:

| Agency | Total Requests | Recorded Closure Rate |
|---|---:|---:|
| EDC | 528 | 67.61% |
| TLC | 1,036 | 84.27% |
| DPR | 2,991 | 86.09% |
| DHS | 1,457 | 88.54% |
| DOHMH | 2,324 | 95.40% |

Visualization:
Agency recorded closure-rate comparison chart.

Observation:
EDC has a relatively low recorded closure rate,
while DPR has 416 requests without recorded closure.

Business Interpretation:
Both closure proportions and absolute unresolved
record counts should be considered when reviewing
potential service backlogs.

Limitation:
Recorded closure is based on the availability of
a closure date and is not a measure of satisfaction.

Different request ages and case types may influence
agency closure rates.


## Investigation 15 — Complaint Priority Analysis

Business Question:
Which complaint categories combine high sampled demand
with long median resolution durations?

Method:
Apply a rule-based analytical classification.

Eligibility and Classification Rules:

1. Minimum 100 valid resolution durations.
2. Total request volume at or above the third quartile
   of eligible category volumes.
3. Median resolution duration exceeding 72 hours.

Calculated Volume Threshold:
1,153.75 requests.

Results:

| Category | Total Requests | Valid Durations | Median Days |
|---|---:|---:|---:|
| UNSANITARY CONDITION | 3,253 | 3,245 | 10.81 |
| Plumbing | 1,950 | 1,944 | 7.97 |
| PAINT/PLASTER | 1,681 | 1,677 | 6.85 |
| DOOR/WINDOW | 1,191 | 1,187 | 12.45 |

Summary:

| Metric | Value |
|---|---:|
| High-Priority Categories | 4 |
| Requests Within These Categories | 8,075 |
| Share of Total Sampled Requests | 8.075% |

Visualization:
Complaint volume versus median resolution scatter plot
and high-priority category ranking.

Observation:
Four complaint categories satisfy both the volume
and resolution-duration criteria.

Business Interpretation:
These categories provide candidates for further
workload and resolution-process investigation.

Limitation:
Priority classification is based on analytical rules,
not official emergency severity.

The 72-hour threshold is an illustrative project
benchmark, not an official SLA.


## Overall Business Findings

1. Parking and residential noise are leading sampled
   complaint categories.

2. NYPD and HPD account for a substantial share
   of recorded agency workload.

3. Brooklyn contributes the largest sampled
   borough complaint volume.

4. Resolution durations exhibit strong right skew,
   making the median an appropriate primary KPI.

5. Approximately 24.09% of valid resolution durations
   exceed the illustrative 72-hour benchmark.

6. Four complaint categories combine relatively
   high volume with prolonged median duration.

7. Geographic and temporal concentrations provide
   starting points for evidence-informed service planning.


## Conclusion

All 15 mentor-specified analytical investigations
were completed using Python EDA and MySQL.

Results are presented through the interactive
UrbanPulse Streamlit dashboard.

The findings support exploratory complaint-demand
and resolution-performance analysis while preserving
the limitations of sampled administrative data.

The analysis does not claim causation, citywide
representativeness or independently verified
service quality.

## Final Business Recommendations

### 1. Complaint Demand Management

Illegal Parking and residential noise represent major
sources of sampled complaint demand.

Service managers should investigate recurring complaint
patterns and assess whether targeted operational
interventions are appropriate.

### 2. Agency Workload Management

NYPD and HPD together account for approximately 68.37%
of sampled requests.

Agency-level workload should be evaluated alongside
complaint complexity, staffing and available resources.

Complaint counts alone should not determine resource
allocation.

### 3. Geographic Service Planning

Brooklyn contributes the largest sampled borough volume.

Geographic concentration analysis can help identify
locations requiring further investigation.

Population, reporting behavior and coordinate quality
should be considered before making geographic comparisons.

### 4. Resolution Performance Monitoring

The resolution-duration distribution is strongly right-skewed.

Median duration should be monitored alongside the mean,
distribution statistics and prolonged-resolution indicators.

The 72-hour analytical benchmark can help identify
cases requiring additional investigation, without
being treated as an official service-level standard.

### 5. Priority-Based Investigation

Four complaint categories satisfy the project's
high-volume and prolonged-resolution criteria:

- UNSANITARY CONDITION
- Plumbing
- PAINT/PLASTER
- DOOR/WINDOW

These categories represent 8,075 sampled requests.

Service managers may investigate their resolution
procedures, workload and operational dependencies.

### 6. Data Quality Improvement

The investigation identified:

- 290 closure-status mismatches.
- 35 negative recorded resolution durations.
- 1,303 records with resolution-action update dates
  preceding complaint creation dates.
- 1,402 records without usable coordinate pairs.

Improving the consistency of timestamp, status and
geographic fields could strengthen future analytical
reliability.

## Final Project Conclusion

UrbanPulse demonstrates an end-to-end civic data
analytics workflow using real-world NYC 311 records.

The project successfully integrates API extraction,
reproducible sampling, data cleaning, feature engineering,
statistical analysis, SQL investigations and interactive
dashboard visualization.

The analysis identifies complaint demand patterns,
recorded resolution characteristics, geographic
concentrations and potential areas for further
operational investigation.

The findings are intended to support evidence-informed
decision-making rather than establish causal relationships
or independently verified service-performance ratings.

The project emphasizes reproducibility, data integrity,
responsible interpretation and effective communication
of analytical findings.