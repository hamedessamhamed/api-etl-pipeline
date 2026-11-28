import logging
import os
import sqlite3

import pandas as pd

logger = logging.getLogger("ETL")


def save_to_csv(df, output_dir):
    os.makedirs(output_dir, exist_ok=True)

    file_path = os.path.join(output_dir, "cleaned_users.csv")
    df.to_csv(file_path, index=False)

    logger.info("CSV file saved: %s", file_path)


def save_to_json(df, output_dir):
    os.makedirs(output_dir, exist_ok=True)

    file_path = os.path.join(output_dir, "cleaned_users.json")
    df.to_json(file_path, orient="records", indent=4, date_format="iso")

    logger.info("JSON file saved: %s", file_path)


def load_to_sql(df, db_path, table_name):
    logger.info("Starting data loading")

    conn = sqlite3.connect(db_path)
    try:
        df.to_sql(table_name, conn, if_exists="replace", index=False)
    except Exception:
        logger.exception("Failed to load data into table: %s", table_name)
        raise
    finally:
        conn.close()

    logger.info(
        "Successfully loaded data into table: %s. Rows: %d, Columns: %d",
        table_name,
        df.shape[0],
        df.shape[1],
    )


def verify_load(db_path, table_name, sample_size=5):
    """Confirm the data really landed in SQLite: row count + a small sample."""
    conn = sqlite3.connect(db_path)
    try:
        count = pd.read_sql_query(
            f"SELECT COUNT(*) AS total FROM {table_name}", conn
        )
        sample = pd.read_sql_query(
            f"SELECT * FROM {table_name} LIMIT {int(sample_size)}", conn
        )
    finally:
        conn.close()

    logger.info(
        "Verification: %d rows in table %s", int(count["total"].iloc[0]), table_name
    )
    return sample
