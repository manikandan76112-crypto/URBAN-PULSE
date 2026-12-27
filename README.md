<<<<<<< HEAD
# URBAN-PULSE
=======
# UrbanPulse

## NYC 311 Citizen Complaint Intelligence & Resolution Analytics

UrbanPulse is an end-to-end data analytics project designed
to investigate citizen service-request patterns, recorded
closure performance, geographic complaint concentrations
and analytical priority categories using NYC 311 data.

---

## 1. Project Objectives

- Collect and prepare real-world public service-request data.
- Understand complaint demand across categories and agencies.
- Investigate temporal and geographic complaint patterns.
- Evaluate recorded resolution durations and closure rates.
- Identify categories with high demand and prolonged resolution.
- Present actionable analytical findings through an
  interactive Streamlit dashboard.

## 2. Business Use Cases

The project supports exploratory analysis for:

- Municipal administrators
- Public-service agency managers
- Urban planners
- Data analysts
- Civic service researchers

UrbanPulse provides evidence to support workload assessment,
service-demand investigation and resolution-performance review.

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Data processing and analysis |
| Requests | API extraction |
| Pandas | Cleaning and feature engineering |
| NumPy | Numerical calculations |
| Matplotlib | Statistical visualization |
| Seaborn | Exploratory data visualization |
| SciPy | Statistical analysis |
| MySQL 8.0 | Structured data storage |
| SQLAlchemy | Database connectivity |
| PyMySQL | MySQL database driver |
| Plotly | Interactive visualization |
| Streamlit | Dashboard development |
| Python-dotenv | Environment configuration |
| Jupyter Notebook | Extraction, cleaning and EDA |

## 4. Dataset Information

Data Source:
NYC Open Data — 311 Service Requests from 2020 to Present

Official Dataset:
https://data.cityofnewyork.us/d/erm2-nwe9

API Endpoint:
https://data.cityofnewyork.us/resource/erm2-nwe9.json

| Dataset Property | Value |
|---|---|
| Sample Year | 2025 |
| Final Sample | 100,000 records |
| Original Source Fields | 25 |
| Derived Fields | 14 |
| Final Dataset Columns | 39 |
| Duplicate Complaint IDs | 0 |
| Random Seed | 42 |
| Original Extraction Date | 16 December 2026 (based on file timestamps) |

## 5. Sampling Methodology

A reproducible time-interval sampling approach was used.

1. Divide 2025 into four-hour intervals.
2. Group intervals by month and starting-hour band.
3. Select one interval from each group using random seed 42.
4. Retrieve requests within the 72 selected intervals.
5. Validate the extracted candidate records.
6. Randomly select 100,000 records using seed 42.
7. Preserve the original raw dataset separately.

The original extraction collected 116,417 candidate records.

The 72 selected intervals represent 288 nominal sampled hours.

Saved checkpoints allow offline reconstruction of the
original sample.

The exact reconstructed raw CSV values were verified
against the original dataset.

A future live API extraction may produce different results
because NYC Open Data records are updated over time.

## 6. Project Workflow

```mermaid
flowchart TD
    A[NYC Open Data API] --> B[Data Extraction]
    B --> C[Raw CSV]
    C --> D[Data Cleaning]
    D --> E[Feature Engineering]
    E --> F[Cleaned CSV]
    F --> G[Python EDA]
    F --> H[MySQL Staging]
    H --> I[Database Validation]
    I --> J[Published MySQL Table]
    J --> K[SQL Investigations]
    J --> Q[Dashboard Queries]
    Q --> L[Streamlit Dashboard]
    G --> M[Analytical Documentation]
    K --> M
    L --> M
```


## 7. Project Structure

```text
guvi project 1/
|-- .streamlit/
|   `-- config.toml
|-- dashboard/
|   |-- assets/
|   |   `-- style.css
|   |-- views/
|   |   |-- executive_overview.py
|   |   |-- complaint_demand.py
|   |   |-- resolution_performance.py
|   |   |-- geographic_intelligence.py
|   |   |-- priority_analysis.py
|   |   `-- record_explorer.py
|   |-- app.py
|   |-- components.py
|   `-- filters.py
|-- data/
|   |-- raw/
|   |   |-- checkpoints_2025/
|   |   `-- nyc311_raw.csv
|   `-- processed/
|       `-- nyc311_cleaned.csv
|-- notebooks/
|   |-- 01_Data_Extraction.ipynb
|   |-- 02_Data_Cleaning.ipynb
|   `-- 03_EDA.ipynb
|-- reports/
|   |-- data_dictionary.csv
|   |-- cleaning_validation_log.md
|   `-- analytical_investigations.md
|-- sql/
|   |-- schema.sql
|   |-- publish.sql
|   `-- analysis.sql
|-- src/
|   |-- db.py
|   |-- dashboard_db.py
|   |-- dashboard_queries.py
|   |-- extract_data.py
|   |-- load_data.py
|   `-- validate_load.py
|-- .gitignore
|-- requirements.txt
`-- README.md
```

## 8. Installation

### Prerequisites

- Python
- MySQL Server 8.0
- A Python-compatible IDE or terminal
- Access to the provided dataset files

### Create a virtual environment

```powershell
python -m venv .venv
```

### Activate the virtual environment on Windows

```powershell
.\.venv\Scripts\Activate.ps1
```

### Install dependencies

```powershell
python -m pip install -r requirements.txt
```

The requirements file records package versions from
the development environment.

## 9. Database Configuration

Database name: urban_pulse_db

Main table: service_requests

Create a local .env file in the project root.

Required environment variables:

- DB_HOST
- DB_PORT
- DB_NAME
- DB_USER
- DB_PASSWORD
- DB_READ_USER
- DB_READ_PASSWORD

Configure these variables using your local MySQL credentials.
Do not commit the .env file to version control.





Two separate database accounts are used:

- urban_loader: data loading and database preparation.
- urban_reader: read-only dashboard access.

Actual credentials are not included in the repository.

For a fresh installation, connect to MySQL using an
administrative account and create the database:

```sql
CREATE DATABASE IF NOT EXISTS urban_pulse_db
CHARACTER SET utf8mb4;

USE urban_pulse_db;

SOURCE sql/schema.sql;
```

Create dedicated MySQL accounts using unique, strong
passwords.

Required loader privileges:

```sql
GRANT SELECT, INSERT, CREATE, DROP, ALTER, INDEX
ON urban_pulse_db.*
TO 'urban_loader'@'127.0.0.1';
```

Required dashboard reader privileges:

```sql
GRANT SELECT
ON urban_pulse_db.service_requests
TO 'urban_reader'@'127.0.0.1';
```

The accounts must exist before applying these grants.

Do not use the MySQL root account for normal
dashboard operations.

Do not rerun schema creation against an existing
validated database without reviewing the SQL first.

## 10. Execution Workflow

### Verify the preserved extraction

The existing raw CSV and checkpoint files are required.

```powershell
python src/extract_data.py
```

This runs offline and verifies the reconstructed sample
against the original raw dataset.

### Data cleaning

Execute:

notebooks/02_Data_Cleaning.ipynb

This notebook prepares the 39-column cleaned dataset.

The supplied cleaned CSV can also be used directly
when demonstrating the existing validated project.

### Pre-loading validation

```powershell
python src/load_data.py
```

Default execution validates the dataset and schema
without modifying database records.

### Load staging data

For a fresh database setup or explicitly intended refresh:

```powershell
python src/load_data.py --load
```

This command rebuilds the staging table.

### Validate staging data

```powershell
python src/validate_load.py --table service_requests_staging
```

Proceed only after all staging validation checks pass.

### Publish validated staging data

Connect to MySQL using urban_loader.

```sql
SET @urbanpulse_publish = 1;

SOURCE sql/publish.sql;
```

The publication script preserves the previous table
under a unique backup name.

Do not execute publication against an existing working
database unless a refresh is intended.

### Verify published data

```powershell
python src/validate_load.py --table service_requests
```

### Execute SQL investigations

Connect to MySQL using urban_reader:

```sql
SOURCE sql/analysis.sql;
```

### Exploratory data analysis

Execute or inspect:

notebooks/03_EDA.ipynb

The notebook contains the analytical calculations,
visualizations and statistical investigations.

## 11. Launch the Dashboard

```powershell
python -m streamlit run dashboard/app.py --server.address 127.0.0.1
```

Open:

http://127.0.0.1:8501

## 12. Dashboard Features

UrbanPulse includes six navigable analytical pages.

| Page | Purpose |
|---|---|
| Executive Overview | Overall service performance |
| Complaint Demand | Category, agency and temporal demand |
| Resolution Performance | Closure and resolution analysis |
| Geographic Intelligence | Complaint concentration and location coverage |
| Priority Analysis | High-volume and long-duration categories |
| Record Explorer | Filtered complaint record inspection |

Global dashboard filters include:

- Creation date range
- Borough
- Complaint type

### Interactive Dashboard Features

- Dark-themed interface with six analytical pages.
- Horizontal global filters for date range, borough
  and complaint type.
- Sidebar navigation and Reset Filters button.
- Persistent page selection when changing filters.
- Five dynamic KPI cards.
- Interactive Plotly charts and geographic map.
- Record pagination with Previous and Next buttons.
- Customizable visible columns in Record Explorer.
- Current-page CSV download.
- Empty-result and insufficient sample-size handling.
- Database connection-error handling.

## 13. Five Core KPIs

| KPI | Definition | Overall Result |
|---|---|---:|
| Total Requests | Distinct complaint identifiers | 100,000 |
| Recorded Closure Rate | Percentage with a closure date | 98.61% |
| No Recorded Closure | Requests without a closure date | 1,395 |
| Median Resolution | Median valid duration | 6.38 hours |
| Over 72 Hours | Percentage of valid durations above 72 hours | 24.09% |

Closure is based on recorded closure-date availability.

The 72-hour threshold is an illustrative project-defined
benchmark, not an official service-level agreement.

## 14. Key Findings

- Illegal Parking is the largest sampled complaint category,
  with 16,479 requests.
- NYPD has the highest sampled agency workload,
  with 48,245 requests.
- Brooklyn contributes 29,295 sampled requests.
- July has the highest monthly sampled complaint volume.
- Resolution duration is strongly right-skewed.
- The median resolution duration is 6.38 hours compared
  with a mean of 243.18 hours.
- 15,547 statistical duration outliers were identified.
- 98,598 requests contain usable geographic coordinates.
- Four complaint categories satisfy the analytical
  high-priority criteria.

## 15. Data Quality and Validation

| Validation Metric | Result |
|---|---:|
| Total Records | 100,000 |
| Unique Complaint IDs | 100,000 |
| Recorded Closures | 98,605 |
| Valid Resolution Durations | 98,570 |
| Durations Exceeding 72 Hours | 23,742 |
| Valid Coordinate Pairs | 98,598 |

All six aggregate metrics and all complaint identifiers
matched between the cleaned CSV and published MySQL table.

Twenty deterministically selected sample records
were also compared successfully.

## 16. Testing Status

| Test | Result |
|---|---|
| Offline Extraction Reconstruction | Passed |
| Original CSV Comparison | Passed |
| Pre-Loading Validation | Passed |
| Published Database Reconciliation | Passed |
| Sample Record Verification | Passed |
| Fifteen SQL Investigations | Passed |
| Dashboard Navigation | Passed |
| KPI Verification | Passed |
| Global Filters | Passed |
| Record Pagination | Passed |
| Empty-Result Handling | Passed |
| Database Connection-Error Handling | Passed |
| Combined Filter Testing | Passed |
| Filter Reset | Passed |
| Page Selection Persistence | Passed |
| Interactive Geographic Map | Passed |
| Record Explorer Column Selection | Passed |
| Current-Page CSV Download | Passed |
| Insufficient Sample-Size Handling | Passed |

The original staging load and publication were successfully
performed during development.

The revised retry and publication implementations have not
been exercised in a subsequent live refresh.

## 17. Supporting Documentation

- Data dictionary: reports/data_dictionary.csv
- Cleaning log: reports/cleaning_validation_log.md
- Investigation report: reports/analytical_investigations.md
- Visualization evidence: notebooks/03_EDA.ipynb
- Reproducible SQL investigations: sql/analysis.sql

## 18. Limitations

- The dataset represents a sample of reported complaints,
  not the complete NYC 311 request population.
- Sampling exposure varies across weekday-hour combinations.
- Only one calendar year was investigated.
- Missing or inconsistent records limit some analyses.
- Geographic counts are not population-adjusted.
- Recorded closure does not establish citizen satisfaction.
- Agency comparisons are affected by complaint case mix.
- Statistical outliers may represent legitimate long cases.
- Priority classifications are analytical indicators,
  not official emergency-severity classifications.

## 19. Learning Outcomes

This project demonstrates practical knowledge of:

- REST API data extraction
- Reproducible sampling
- Python data cleaning
- Feature engineering
- Exploratory data analysis
- Descriptive statistics
- Outlier investigation
- MySQL database management
- SQL aggregation and window functions
- Data reconciliation
- Streamlit dashboard development
- Responsible business interpretation
- Technical documentation

## 20. Acknowledgements

Dataset provided by NYC Open Data and NYC 311.

The project follows the UrbanPulse project reference
and analytical requirements provided by the GUVI mentor.
>>>>>>> 25554e3 (project file)
