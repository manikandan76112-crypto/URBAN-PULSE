# Step 9.2.4 - Reproducible NYC 311 data extraction
# Business Question:
# How can we collect a reproducible, analysis-ready raw sample
# of NYC 311 citizen service requests across 2025?
#
# Default mode: Offline reconstruction and verification
# Optional mode: Fetch missing API checkpoints

import argparse
import hashlib
import io
import json
import time

from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


PROJECT_ROOT = Path(__file__).resolve().parent.parent

API_URL = (
    "https://data.cityofnewyork.us/"
    "resource/erm2-nwe9.json"
)

TARGET_RECORDS = 100000
BATCH_SIZE = 5000
RANDOM_SEED = 42
REQUEST_TIMEOUT = 120

RAW_FILE = (
    PROJECT_ROOT / "data" / "raw" / "nyc311_raw.csv"
)

DEFAULT_CHECKPOINT_DIR = (
    PROJECT_ROOT / "data" / "raw" / "checkpoints_2025"
)


SELECTED_COLUMNS = [
    "unique_key",
    "created_date",
    "closed_date",
    "due_date",
    "resolution_action_updated_date",
    "agency",
    "agency_name",
    "complaint_type",
    "descriptor",
    "descriptor_2",
    "status",
    "resolution_description",
    "borough",
    "city",
    "incident_zip",
    "latitude",
    "longitude",
    "street_name",
    "community_board",
    "council_district",
    "police_precinct",
    "location_type",
    "address_type",
    "facility_type",
    "open_data_channel_type",
]


# Step 1 - Generate reproducible sampling intervals

def create_sampling_windows():

    all_windows = pd.DataFrame({
        "start": pd.date_range(
            start="2025-01-01",
            end="2026-01-01",
            freq="4h",
            inclusive="left"
        )
    })

    all_windows["month"] = all_windows["start"].dt.month
    all_windows["hour"] = all_windows["start"].dt.hour

    sample_windows = (
        all_windows
        .groupby(["month", "hour"])
        .sample(n=1, random_state=RANDOM_SEED)
        .sort_values("start")
        .reset_index(drop=True)
    )

    sample_windows["end"] = (
        sample_windows["start"]
        + pd.Timedelta(hours=4)
    )

    if len(sample_windows) != 72:
        raise ValueError(
            "Expected exactly 72 sampling intervals."
        )

    return sample_windows


# Step 2 - Configure API retry handling

def create_session():

    retry = Retry(
        total=3,
        backoff_factor=2,
        status_forcelist=[
            429, 500, 502, 503, 504
        ],
        allowed_methods=["GET"],
        respect_retry_after_header=True
    )

    session = requests.Session()

    session.mount(
        "https://",
        HTTPAdapter(max_retries=retry)
    )

    return session


# Step 3 - Retrieve one complete sampling interval

def fetch_window(session, start, end):

    window_filter = (
        f"created_date >= '{start.isoformat()}' "
        f"AND created_date < '{end.isoformat()}'"
    )

    window_records = []
    offset = 0

    while True:

        parameters = {
            "$select": ",".join(SELECTED_COLUMNS),
            "$where": window_filter,
            "$limit": BATCH_SIZE,
            "$offset": offset,
            "$order": "created_date ASC, unique_key ASC"
        }

        response = session.get(
            API_URL,
            params=parameters,
            timeout=REQUEST_TIMEOUT
        )

        response.raise_for_status()

        batch_records = response.json()

        if not isinstance(batch_records, list):
            raise ValueError(
                "Unexpected API response format."
            )

        window_records.extend(batch_records)

        if len(batch_records) < BATCH_SIZE:
            break

        offset += len(batch_records)

        time.sleep(0.5)

    return window_records


# Step 4 - Validate or initialize the sampling metadata

def verify_sampling_metadata(
    sample_windows,
    checkpoint_dir,
    fetch_missing
):

    periods_file = (
        checkpoint_dir / "sampling_periods.csv"
    )

    if periods_file.exists():

        saved_periods = pd.read_csv(
            periods_file,
            parse_dates=["start", "end"]
        )

        pd.testing.assert_frame_equal(
            saved_periods[
                ["start", "month", "hour", "end"]
            ].reset_index(drop=True),

            sample_windows[
                ["start", "month", "hour", "end"]
            ].reset_index(drop=True),

            check_dtype=False
        )

        print("Sampling metadata verified.")

    elif fetch_missing:

        checkpoint_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        sample_windows.to_csv(
            periods_file,
            index=False,
            mode="x"
        )

    else:

        raise FileNotFoundError(
            f"Missing sampling metadata: {periods_file}"
        )


# Step 5 - Validate individual checkpoint records

def validate_window(records, start, end):

    if not isinstance(records, list):
        raise ValueError(
            "Checkpoint must contain a list of records."
        )

    if not all(isinstance(row, dict) for row in records):
        raise ValueError(
            "Invalid record structure in checkpoint."
        )

    if not records:
        return

    frame = pd.DataFrame(
        records,
        columns=SELECTED_COLUMNS
    )

    created_dates = pd.to_datetime(
        frame["created_date"],
        errors="coerce"
    )

    if created_dates.isna().any():
        raise ValueError(
            f"Invalid creation dates in interval {start}"
        )

    outside_window = (
        (created_dates < start)
        | (created_dates >= end)
    )

    if outside_window.any():
        raise ValueError(
            f"Records outside interval {start}"
        )


# Step 6 - Load checkpoints or fetch missing intervals

def collect_records(
    sample_windows,
    checkpoint_dir,
    fetch_missing=False
):

    verify_sampling_metadata(
        sample_windows,
        checkpoint_dir,
        fetch_missing
    )

    all_records = []
    reused_intervals = 0
    fetched_intervals = 0

    with create_session() as session:

        for index, row in sample_windows.iterrows():

            start = row["start"]
            end = row["end"]

            checkpoint_file = checkpoint_dir / (
                start.strftime("%Y%m%d_%H%M")
                + ".json"
            )

            if checkpoint_file.exists():

                records = json.loads(
                    checkpoint_file.read_text(
                        encoding="utf-8"
                    )
                )

                reused_intervals += 1

                source = "Checkpoint"

            elif fetch_missing:

                records = fetch_window(
                    session, start, end
                )

                validate_window(
                    records, start, end
                )

                temp_file = (
                    checkpoint_file.with_suffix(".tmp")
                )

                temp_file.write_text(
                    json.dumps(records),
                    encoding="utf-8"
                )

                temp_file.replace(checkpoint_file)

                fetched_intervals += 1

                source = "API"

                time.sleep(0.5)

            else:

                raise FileNotFoundError(
                    f"Missing checkpoint: "
                    f"{checkpoint_file.name}\n"
                    "Offline mode stopped without "
                    "contacting the API."
                )

            validate_window(
                records, start, end
            )

            all_records.extend(records)

            print(
                f"Interval {index + 1}/72"
                f" | {source}"
                f" | Records: {len(records)}"
            )

    candidate_df = pd.DataFrame(
        all_records,
        columns=SELECTED_COLUMNS
    )

    return (
        candidate_df,
        reused_intervals,
        fetched_intervals
    )


# Step 7 - Validate candidate records

def validate_candidates(
    candidate_df,
    sample_windows
):

    complaint_ids = (
        candidate_df["unique_key"]
        .astype("string")
        .str.strip()
    )

    if complaint_ids.isna().any():
        raise ValueError("Missing complaint IDs.")

    if complaint_ids.eq("").any():
        raise ValueError("Blank complaint IDs.")

    if complaint_ids.duplicated().any():
        raise ValueError("Duplicate complaint IDs.")

    created_dates = pd.to_datetime(
        candidate_df["created_date"],
        errors="coerce"
    )

    if created_dates.isna().any():
        raise ValueError("Invalid creation dates.")

    outside_intervals = (
        ~created_dates.dt.floor("4h").isin(
            sample_windows["start"]
        )
    )

    if outside_intervals.any():
        raise ValueError(
            "Records outside selected intervals."
        )

    if created_dates.dt.month.nunique() != 12:
        raise ValueError(
            "Candidate data does not cover all 12 months."
        )

    if len(candidate_df) < TARGET_RECORDS:
        raise ValueError(
            "Insufficient records for target sample."
        )

    print("\nCandidate validation passed!")
    print("Candidate records:", len(candidate_df))
    print("Source columns:", len(candidate_df.columns))
    print("Unique complaint IDs:", complaint_ids.nunique())


# Step 8 - Generate the original random sample

def create_final_sample(candidate_df):

    raw_df = candidate_df.sample(
        n=TARGET_RECORDS,
        random_state=RANDOM_SEED
    )

    raw_df = raw_df.sort_values(
        ["created_date", "unique_key"]
    ).reset_index(drop=True)

    if raw_df.shape != (TARGET_RECORDS, 25):

        raise ValueError(
            "Unexpected final sample dimensions."
        )

    sample_dates = pd.to_datetime(
        raw_df["created_date"],
        errors="coerce"
    )

    if sample_dates.dt.month.nunique() != 12:

        raise ValueError(
            "Final sample does not cover all 12 months."
        )

    print("\nFinal sample shape:", raw_df.shape)

    print("\nMonthly sample distribution:")

    print(
        sample_dates.dt.to_period("M")
        .value_counts()
        .sort_index()
    )

    return raw_df


# Step 9 - Compare with the original raw dataset

def verify_existing_raw_file(raw_df):

    if not RAW_FILE.exists():

        raise FileNotFoundError(
            f"Original raw file not found: {RAW_FILE}"
        )

    original_df = pd.read_csv(
        RAW_FILE,
        dtype=str,
        keep_default_na=False
    )

    reconstructed_df = pd.read_csv(
        io.StringIO(
            raw_df.to_csv(index=False)
        ),
        dtype=str,
        keep_default_na=False
    )

    pd.testing.assert_frame_equal(
        original_df,
        reconstructed_df
    )

    print("\nAll original CSV values match!")
    print("Extraction reproducibility verified.")
    print("Original dataset was not modified.")


# Step 10 - Save a new snapshot without overwriting files

def save_new_snapshot(
    raw_df,
    output_file,
    candidate_count,
    reused_intervals,
    fetched_intervals
):

    output_file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    metadata_file = output_file.with_suffix(
        ".metadata.json"
    )

    if output_file.exists() or metadata_file.exists():

        raise FileExistsError(
            "Output or metadata file already exists."
        )

    raw_df.to_csv(
        output_file,
        index=False,
        mode="x"
    )

    checksum = hashlib.sha256(
        output_file.read_bytes()
    ).hexdigest()

    metadata = {
        "source": API_URL,
        "snapshot_generated_utc": (
            datetime.now(timezone.utc).isoformat()
        ),
        "year": 2025,
        "random_seed": RANDOM_SEED,
        "sampled_intervals": 72,
        "interval_hours": 4,
        "batch_size": BATCH_SIZE,
        "candidate_records": candidate_count,
        "final_records": len(raw_df),
        "selected_columns": SELECTED_COLUMNS,
        "reused_intervals": reused_intervals,
        "fetched_intervals": fetched_intervals,
        "sha256": checksum,
        "note": (
            "Reused checkpoints may contain records "
            "retrieved during previous extraction runs."
        )
    }

    with metadata_file.open(
        "x", encoding="utf-8"
    ) as file:

        json.dump(
            metadata,
            file,
            indent=4
        )

    print("\nNew snapshot saved:", output_file)
    print("Metadata saved:", metadata_file)


# Step 11 - Main execution workflow

def main():

    parser = argparse.ArgumentParser(
        description=(
            "UrbanPulse NYC 311 extraction pipeline"
        )
    )

    parser.add_argument(
        "--checkpoint-dir",
        type=Path,
        default=DEFAULT_CHECKPOINT_DIR
    )

    parser.add_argument(
        "--fetch-missing",
        action="store_true",
        help="Explicitly allow missing API intervals."
    )

    parser.add_argument(
        "--output",
        type=Path,
        help="Save as a new CSV instead of verifying."
    )

    args = parser.parse_args()

    if args.fetch_missing and args.output is None:

        parser.error(
            "--fetch-missing requires --output."
        )

    if args.output is not None:

        if args.output.resolve() == RAW_FILE.resolve():

            parser.error(
                "Overwriting the original raw CSV "
                "is not allowed."
            )

        if (
            args.output.exists()
            or args.output.with_suffix(
                ".metadata.json"
            ).exists()
        ):

            parser.error(
                "Output or metadata already exists."
            )

    print("=" * 55)
    print("URBANPULSE - NYC 311 EXTRACTION")
    print("=" * 55)

    print(
        "Mode:",
        "API recovery"
        if args.fetch_missing
        else "Offline checkpoint reconstruction"
    )

    sample_windows = create_sampling_windows()

    (
        candidate_df,
        reused_intervals,
        fetched_intervals

    ) = collect_records(
        sample_windows,
        args.checkpoint_dir,
        args.fetch_missing
    )

    validate_candidates(
        candidate_df,
        sample_windows
    )

    raw_df = create_final_sample(
        candidate_df
    )

    if args.output is None:

        verify_existing_raw_file(raw_df)

    else:

        save_new_snapshot(
            raw_df,
            args.output,
            len(candidate_df),
            reused_intervals,
            fetched_intervals
        )

    print("\nReused intervals:", reused_intervals)
    print("API-fetched intervals:", fetched_intervals)
    print("\nPipeline completed successfully!")


if __name__ == "__main__":

    main()