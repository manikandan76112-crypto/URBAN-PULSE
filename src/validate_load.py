# Step 9.2.9 - Validate staging and published MySQL data

import argparse
import pandas as pd

from sqlalchemy import text, bindparam
from db import engine, project_root


def validate_load(table_name):

    # Allow only recognized table names

    allowed_tables = {
        "service_requests",
        "service_requests_staging"
    }

    if table_name not in allowed_tables:
        raise ValueError("Invalid validation table.")

    clean_file = (
        project_root
        / "data"
        / "processed"
        / "nyc311_cleaned.csv"
    )

    df = pd.read_csv(
        clean_file,
        dtype=str,
        keep_default_na=False,
        na_values=[""]
    )

    if df.empty:
        raise ValueError("Cleaned dataset is empty.")

    if df["unique_key"].isna().any():
        raise ValueError("Missing complaint IDs.")

    if not df["unique_key"].is_unique:
        raise ValueError("Duplicate complaint IDs.")

    print("=" * 55)
    print("URBANPULSE - DATABASE VALIDATION")
    print("=" * 55)
    print("Validation table:", table_name)

    # Step 1 - Calculate expected CSV metrics

    expected = {
        "total_records": len(df),

        "unique_requests":
            df["unique_key"].nunique(),

        "recorded_closed":
            df["is_closed"].eq("True").sum(),

        "valid_durations":
            df["resolution_hours"].notna().sum(),

        "over_72_hours":
            df["over_72_hours"].eq("True").sum(),

        "valid_coordinates":
            df["has_valid_coordinates"].eq("True").sum()
    }

    # Step 2 - Retrieve corresponding database metrics

    query = text(f"""
        SELECT
            COUNT(*) AS total_records,

            COUNT(DISTINCT unique_key)
                AS unique_requests,

            COALESCE(SUM(is_closed), 0)
                AS recorded_closed,

            COUNT(resolution_hours)
                AS valid_durations,

            COALESCE(SUM(over_72_hours), 0)
                AS over_72_hours,

            COALESCE(SUM(has_valid_coordinates), 0)
                AS valid_coordinates

        FROM {table_name}
    """)

    # Step 3 - Select reproducible sample records

    sample_columns = [
        "unique_key",
        "created_date",
        "closed_date",
        "agency",
        "complaint_type",
        "borough",
        "status",
        "resolution_hours"
    ]

    sample_csv = df[sample_columns].sample(
        n=min(20, len(df)),
        random_state=42
    )

    sample_ids = sample_csv["unique_key"].tolist()

    sample_query = text(f"""
        SELECT
            {", ".join(sample_columns)}
        FROM {table_name}
        WHERE unique_key IN :sample_ids
    """).bindparams(
        bindparam("sample_ids", expanding=True)
    )

    with engine.connect() as connection:

        actual = dict(
            connection.execute(query)
            .mappings()
            .one()
        )

        database_ids = set(
            connection.execute(
                text(
                    f"SELECT unique_key "
                    f"FROM {table_name}"
                )
            ).scalars()
        )

        sample_db = pd.read_sql_query(
            sample_query,
            connection,
            params={"sample_ids": sample_ids}
        )

    # Step 4 - Compare aggregate metrics

    comparison = pd.DataFrame({
        "CSV": expected,
        "MySQL": actual
    })

    comparison["Match"] = (
        comparison["CSV"] == comparison["MySQL"]
    )

    print("\nMetric validation:")
    print(comparison)

    if not comparison["Match"].all():
        raise ValueError("Metric validation failed!")

    # Step 5 - Compare all complaint identifiers

    ids_match = (
        set(df["unique_key"]) == database_ids
    )

    print("\nAll complaint IDs match:", ids_match)

    if not ids_match:
        raise ValueError(
            "Complaint ID validation failed!"
        )

    # Step 6 - Normalize sample data types for comparison

    text_columns = [
        "unique_key",
        "agency",
        "complaint_type",
        "borough",
        "status"
    ]

    date_columns = [
        "created_date",
        "closed_date"
    ]

    for frame in [sample_csv, sample_db]:

        for column in text_columns:
            frame[column] = (
                frame[column].astype("string")
            )

        for column in date_columns:
            frame[column] = pd.to_datetime(
                frame[column],
                format="ISO8601",
                errors="raise"
            )

        frame["resolution_hours"] = pd.to_numeric(
            frame["resolution_hours"],
            errors="raise"
        ).astype("float64")

    sample_csv = sample_csv.sort_values(
        "unique_key"
    ).reset_index(drop=True)

    sample_db = sample_db.sort_values(
        "unique_key"
    ).reset_index(drop=True)

    # Step 7 - Verify individual sampled record values

    pd.testing.assert_frame_equal(
        sample_csv,
        sample_db,
        check_dtype=False,
        check_exact=False,
        rtol=1e-9,
        atol=1e-9
    )

    print(
        "\nSample records verified:",
        len(sample_csv)
    )

    print("Sample record validation: Passed")

    print(
        "\nAll database validation checks passed!"
    )


# Step 8 - Configure validation target

def main():

    parser = argparse.ArgumentParser(
        description="UrbanPulse database validation"
    )

    parser.add_argument(
        "--table",
        choices=[
            "service_requests",
            "service_requests_staging"
        ],
        default="service_requests_staging"
    )

    args = parser.parse_args()

    validate_load(args.table)


if __name__ == "__main__":

    main()