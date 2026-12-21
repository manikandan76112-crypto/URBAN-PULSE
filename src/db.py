# Step 6.7 - Configure and test MySQL database connectivity

import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

project_root = Path(__file__).resolve().parent.parent

load_dotenv(project_root / ".env", interpolate=False)

database_url = URL.create(
    drivername="mysql+pymysql",
    username=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
    host=os.environ["DB_HOST"],
    port=int(os.environ["DB_PORT"]),
    database=os.environ["DB_NAME"]
)

engine = create_engine(database_url, pool_pre_ping=True)

if __name__ == "__main__":
    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT DATABASE(), CURRENT_USER()")
        ).one()

        print("Database connection successful!")
        print("Database:", result[0])
        print("Connected user:", result[1])