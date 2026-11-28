# API ETL Pipeline

A small, end-to-end ETL (Extract, Transform, Load) pipeline in Python. It pulls user data from a public REST API, cleans and flattens the nested JSON, validates it, and loads it into SQLite, with CSV and JSON exports and full logging.

## Pipeline

```
DummyJSON API  ->  Extract  ->  Transform  ->  Load  ->  SQLite + CSV + JSON
                                                  \->  Verification
```

| Stage | File | What it does |
|-------|------|--------------|
| Extract | `extract.py` | Calls `https://dummyjson.com/users`, checks the HTTP status, returns a list of users |
| Transform | `transform.py` | Removes duplicates, trims text, converts dates, recalculates age, flattens nested fields (`hair`, `address`, `bank`, `company`, `crypto`), validates the data |
| Load | `load.py` | Saves `cleaned_users.csv` and `cleaned_users.json`, writes the `users` table to SQLite, then verifies the row count |
| Orchestration | `main.py` | Runs the three stages in order and prints a data quality report |
| Logging | `logger_config.py` | Logs to both the console and `logs/etl.log` |

## Data quality checks

Each run validates (and logs, without dropping rows):

- email format, phone format, blood group values, IP addresses
- birth dates in the future
- `age` vs. age calculated from `birthDate`
- outliers in height and weight (IQR method)
- duplicate rows and duplicate IDs, missing values, remaining nested columns

## Getting started

```bash
git clone <your-repo-url>
cd api_etl_project

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python main.py
```

## Output

After a successful run:

```
output/cleaned_users.csv
output/cleaned_users.json
database.db                  # SQLite, table: users
logs/etl.log
```

Quick check of the loaded data:

```bash
sqlite3 database.db "SELECT COUNT(*) FROM users;"
```

## Example run

`python main.py` logs every stage to the console and to `logs/etl.log`:

```
2026-11-25 21:01:53 - INFO - ETL Pipeline Started
2026-11-25 21:01:53 - INFO - Starting data extraction
2026-11-25 21:01:53 - INFO - API response status: 200
2026-11-25 21:01:53 - INFO - Successfully extracted 30 users
2026-11-25 21:01:54 - INFO - Starting data transformation
2026-11-25 21:01:56 - INFO - Data flattening completed
2026-11-25 21:01:56 - INFO - Validation completed. Rows: 30, Columns: 53
2026-11-25 21:01:57 - INFO - Starting data loading
2026-11-25 21:01:57 - INFO - Successfully loaded data into table: users. Rows: 30, Columns: 53
2026-11-25 21:01:57 - INFO - Verification: 30 rows in table users
2026-11-25 21:01:57 - INFO - ETL Pipeline Finished
```

## Project structure

```
api_etl_project/
├── extract.py
├── transform.py
├── load.py
├── logger_config.py
├── main.py
├── requirements.txt
└── README.md
```

## Possible improvements

- Unit tests for the transform functions (`pytest`)
- Retry with backoff when the API call fails
- Drop sensitive columns (e.g. `password`) before storing
- Incremental loads instead of replacing the table
- Scheduling with cron or Airflow
