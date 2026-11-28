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
