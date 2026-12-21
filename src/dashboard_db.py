# Step 8.4.2 - Configure read-only database connection
# Purpose: Retrieve validated MySQL data for the Streamlit dashboard

import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env", interpolate=False)


def get_reader_engine():

    connection_url = URL.create(
        drivername="mysql+pymysql",
        username=os.environ["DB_READ_USER"],
        password=os.environ["DB_READ_PASSWORD"],
        host=os.environ["DB_HOST"],
        port=int(os.getenv("DB_PORT", "3306")),
        database=os.environ["DB_NAME"]
    )

    return create_engine(
        connection_url,
        pool_pre_ping=True
    )


# Test the read-only database connection

if __name__ == "__main__":

    engine = get_reader_engine()

    with engine.connect() as connection:

        database, user = connection.execute(
            text("SELECT DATABASE(), CURRENT_USER()")
        ).one()

        total_records = connection.execute(
            text("SELECT COUNT(*) FROM service_requests")
        ).scalar_one()

        print("Dashboard database connection successful!")
        print("Database:", database)
        print("Connected user:", user)
        print("Total records:", total_records)

    engine.dispose()