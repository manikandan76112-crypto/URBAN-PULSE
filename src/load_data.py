# Step 9.2.12 - Resilient MySQL staging loader


import argparse
import time

import pandas as pd

from sqlalchemy import inspect, text
from sqlalchemy.exc import DBAPIError

from db import engine, project_root


TARGET_RECORDS = 100000
BATCH_SIZE = 1000
MAX_RETRIES = 3

STAGING_TABLE = "service_requests_staging"

TRANSIENT_ERROR_CODES = {
    1205,  # Lock wait timeout
    1213,  # Deadlock
    2006,  # Server connection lost
    2013,  # Connection lost during query
    2055   # Lost server connection
}


# Step 1 - Read and prepare cleaned data

def prepare_data():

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

    # Restore datetime columns

    date_columns = [
        "created_date",
        "closed_date",
        "due_date",
        "resolution_action_updated_date"
    ]

    for column in date_columns:

        df[column] = pd.to_datetime(
            df[column],
            format="ISO8601",
            errors="raise"
        )

    # Restore numeric columns

    numeric_columns = [
        "latitude",
        "longitude",
        "resolution_hours",
        "created_year",
        "created_month",
        "created_hour"
    ]

    for column in numeric_columns:

        df[column] = pd.to_numeric(
            df[column],
            errors="raise"
        )

    # Convert Boolean columns into nullable integers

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

        valid_values = (
            df[column]
            .dropna()
            .isin(["True", "False"])
            .all()
        )

        if not valid_values:
            raise ValueError(
                f"Invalid Boolean values in {column}"
            )

        df[column] = df[column].map({
            "True": 1,
            "False": 0
        }).astype("Int64")

    return df


# Step 2 - Validate dataset against MySQL schema

def validate_data(df):

    schema = inspect(engine).get_columns(
        "service_requests"
    )

    db_columns = [
        column["name"] for column in schema
    ]

    if (
        set(df.columns) != set(db_columns)
        or len(df.columns) != len(db_columns)
    ):
        raise ValueError("Database schema mismatch.")

    if df.shape != (TARGET_RECORDS, 39):
        raise ValueError(
            f"Unexpected dataset shape: {df.shape}"
        )

    if df["unique_key"].isna().any():
        raise ValueError("Missing complaint IDs.")

    if df["unique_key"].str.strip().eq("").any():
        raise ValueError("Blank complaint IDs.")

    if not df["unique_key"].is_unique:
        raise ValueError("Duplicate complaint IDs.")

    if df["created_date"].isna().any():
        raise ValueError("Missing creation dates.")

    if df["resolution_hours"].dropna().lt(0).any():
        raise ValueError("Negative resolution durations.")

    if not df["created_month"].isin(range(1, 13)).all():
        raise ValueError("Invalid creation month.")

    if not df["created_hour"].isin(range(24)).all():
        raise ValueError("Invalid creation hour.")

    # Match database column ordering

    df = df[db_columns]

    # Validate maximum text lengths

    for column in schema:

        limit = getattr(
            column["type"],
            "length",
            None
        )

        if limit is not None:

            max_length = (
                df[column["name"]]
                .dropna()
                .astype(str)
                .str.len()
                .max()
            )

            if (
                pd.notna(max_length)
                and max_length > limit
            ):

                raise ValueError(
                    f"{column['name']} exceeds "
                    "its database length limit."
                )

    print("Dataset shape:", df.shape)
    print("Database columns:", len(db_columns))

    print(
        "All pre-loading validation checks passed!"
    )

    return df


# Step 3 - Prepare a fresh staging table

def create_staging_table():

    with engine.begin() as connection:

        connection.execute(text(
            "DROP TABLE IF EXISTS "
            "service_requests_staging"
        ))

        connection.execute(text(
            "CREATE TABLE service_requests_staging "
            "LIKE service_requests"
        ))

    print("Fresh staging table created!")


# Step 4 - Transactional batch insertion

def insert_records(df):

    with engine.begin() as connection:

        for start in range(
            0, len(df), BATCH_SIZE
        ):

            batch = df.iloc[
                start:start + BATCH_SIZE
            ]

            batch.to_sql(
                STAGING_TABLE,
                con=connection,
                if_exists="append",
                index=False,
                method="multi"
            )

            loaded = start + len(batch)

            if (
                loaded % 10000 == 0
                or loaded == len(df)
            ):

                print(
                    f"Loaded {loaded}/"
                    f"{len(df)} records"
                )

        loaded_count = connection.execute(
            text(
                "SELECT COUNT(*) "
                "FROM service_requests_staging"
            )
        ).scalar_one()

        if loaded_count != len(df):

            raise ValueError(
                "Staging row count mismatch."
            )

    print("Batch transaction committed.")


# Step 5 - Identify temporary database failures

def is_transient_error(error):

    original_error = getattr(
        error, "orig", None
    )

    error_arguments = getattr(
        original_error, "args", ()
    )

    error_code = (
        error_arguments[0]
        if error_arguments
        else None
    )

    return (
        error.connection_invalidated
        or error_code in TRANSIENT_ERROR_CODES
    )


# Step 6 - Retry-safe staging load

def load_with_retry(df):

    for attempt in range(
        1, MAX_RETRIES + 2
    ):

        print(
            f"\nLoading attempt "
            f"{attempt}/{MAX_RETRIES + 1}"
        )

        try:

            create_staging_table()

            insert_records(df)

            print("\nStaging data loaded successfully!")

            return

        except DBAPIError as error:

            if (
                not is_transient_error(error)
                or attempt > MAX_RETRIES
            ):

                print(
                    "Loading stopped. "
                    "Published table was not modified."
                )

                raise

            delay = 2 ** attempt

            print(
                "Temporary database failure. "
                f"Retrying after {delay} seconds."
            )

            engine.dispose()

            time.sleep(delay)


# Step 7 - Main execution workflow

def main():

    parser = argparse.ArgumentParser(
        description="UrbanPulse MySQL staging loader"
    )

    parser.add_argument(
        "--load",
        action="store_true",
        help=(
            "Explicitly rebuild and load "
            "the staging table."
        )
    )

    args = parser.parse_args()

    print("=" * 55)
    print("URBANPULSE - MYSQL LOADING PIPELINE")
    print("=" * 55)

    df = prepare_data()

    df = validate_data(df)

    # Default execution performs validation only

    if not args.load:

        print("\nPre-loading verification completed.")
        print("No database records were modified.")

        print(
            "Use --load to explicitly "
            "rebuild the staging table."
        )

        return

    load_with_retry(df)

    print(
        "\nNext step: validate the staging table "
        "before publication."
    )


if __name__ == "__main__":

    main()