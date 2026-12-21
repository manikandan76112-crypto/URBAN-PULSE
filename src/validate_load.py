# Step 6.11 - Compare cleaned CSV records with MySQL staging records

import pandas as pd
from sqlalchemy import text
from db import engine, project_root

clean_file = project_root / "data" / "processed" / "nyc311_cleaned.csv"

df = pd.read_csv(
    clean_file,
    dtype=str,
    keep_default_na=False,
    na_values=[""]
)

expected = {
    "total_records": len(df),
    "unique_requests": df["unique_key"].nunique(),
    "recorded_closed": df["is_closed"].eq("True").sum(),
    "valid_durations": df["resolution_hours"].notna().sum(),
    "over_72_hours": df["over_72_hours"].eq("True").sum(),
    "valid_coordinates": df["has_valid_coordinates"].eq("True").sum()
}

query = text("""
    SELECT
        COUNT(*) AS total_records,
        COUNT(DISTINCT unique_key) AS unique_requests,
        SUM(is_closed) AS recorded_closed,
        COUNT(resolution_hours) AS valid_durations,
        SUM(over_72_hours) AS over_72_hours,
        SUM(has_valid_coordinates) AS valid_coordinates
    FROM service_requests_staging
""")

with engine.connect() as connection:

    actual = dict(connection.execute(query).mappings().one())

    database_ids = set(
        connection.execute(text(
            "SELECT unique_key FROM service_requests_staging"
        )).scalars()
    )

comparison = pd.DataFrame({
    "CSV": expected,
    "MySQL": actual
})

comparison["Match"] = comparison["CSV"] == comparison["MySQL"]

print(comparison)

ids_match = set(df["unique_key"]) == database_ids

print("All complaint IDs match:", ids_match)

assert comparison["Match"].all(), "Metric validation failed!"
assert ids_match, "Complaint ID validation failed!"

print("All database validation checks passed!")