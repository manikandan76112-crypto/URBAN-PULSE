# Step 6.9 - Prepare and validate cleaned data for MySQL loading

import pandas as pd
from sqlalchemy import inspect
from db import engine, project_root

clean_file = project_root / "data" / "processed" / "nyc311_cleaned.csv"

df = pd.read_csv(
    clean_file,
    dtype=str,
    keep_default_na=False,
    na_values=[""]
)

# Restore datetime columns

date_columns = [
    "created_date", "closed_date", "due_date",
    "resolution_action_updated_date"
]

for column in date_columns:
    df[column] = pd.to_datetime(
        df[column], format="ISO8601", errors="raise"
    )

# Restore numeric columns

numeric_columns = [
    "latitude", "longitude", "resolution_hours",
    "created_year", "created_month", "created_hour"
]

for column in numeric_columns:
    df[column] = pd.to_numeric(df[column], errors="raise")

# Convert Boolean values to database-compatible integers

boolean_columns = [
    "closure_before_creation",
    "deadline_before_creation",
    "update_before_creation",
    "date_quality_issue",
    "has_valid_coordinates",
    "is_closed",
    "closure_status_mismatch",
    "over_72_hours"
]

for column in boolean_columns:

    assert df[column].dropna().isin(["True", "False"]).all()

    df[column] = df[column].map({
        "True": 1,
        "False": 0
    }).astype("Int64")

# Compare CSV columns with MySQL table columns

schema = inspect(engine).get_columns("service_requests")
db_columns = [column["name"] for column in schema]

assert set(df.columns) == set(db_columns), "Schema mismatch!"
assert len(df) == 100000, "Unexpected row count!"
assert df["unique_key"].is_unique, "Duplicate claim IDs!"
assert df["unique_key"].notna().all(), "Missing complaint IDs!"

df = df[db_columns]

# Validate maximum text lengths

for column in schema:

    limit = getattr(column["type"], "length", None)

    if limit is not None:
        max_length = df[column["name"]].dropna().astype(str).str.len().max()

        if pd.notna(max_length) and max_length > limit:
            raise ValueError(
                f"{column['name']} exceeds its database length limit"
            )

print("Dataset shape:", df.shape)
print("Database columns:", len(db_columns))
print("All pre-loading validation checks passed!")


# Step 6.10 - Load validated records into a staging table

from sqlalchemy import text

with engine.begin() as connection:

    connection.execute(text(
        "DROP TABLE IF EXISTS service_requests_staging"
    ))

    connection.execute(text(
        "CREATE TABLE service_requests_staging LIKE service_requests"
    ))

print("Staging table created!")

batch_size = 1000

with engine.begin() as connection:

    for start in range(0, len(df), batch_size):

        batch = df.iloc[start:start + batch_size]

        batch.to_sql(
            "service_requests_staging",
            con=connection,
            if_exists="append",
            index=False,
            method="multi"
        )

        loaded = start + len(batch)

        if loaded % 10000 == 0:
            print(f"Loaded {loaded}/{len(df)} records")

print("Staging data loaded successfully!")