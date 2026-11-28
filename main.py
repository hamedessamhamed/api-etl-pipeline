import logging
import sys

from extract import extract_data
from load import load_to_sql, save_to_csv, save_to_json, verify_load
from logger_config import setup_logging
from transform import generate_data_quality_report, transform_data

OUTPUT_DIR = "output"
DB_PATH = "database.db"
TABLE_NAME = "users"

logger = logging.getLogger("ETL")


def run_etl():
    logger.info("ETL Pipeline Started")

    users = extract_data()
    df = transform_data(users)

    save_to_csv(df, OUTPUT_DIR)
    save_to_json(df, OUTPUT_DIR)
    load_to_sql(df, DB_PATH, TABLE_NAME)

    sample = verify_load(DB_PATH, TABLE_NAME)

    logger.info("ETL Pipeline Finished")
    return df, sample


def main():
    setup_logging()

    try:
        df, _ = run_etl()
    except Exception:
        logger.exception("ETL Pipeline Failed")
        return 1

    print("\nData quality report:")
    print(generate_data_quality_report(df).to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
