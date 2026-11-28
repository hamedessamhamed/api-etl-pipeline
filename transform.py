import ipaddress
import json
import logging

import pandas as pd

logger = logging.getLogger("ETL")

NESTED_COLUMNS = ["hair", "address", "bank", "company", "crypto"]


# ---------------------------------------------------------------- duplicates
def _stringify_nested(df):
    """Turn dict/list cells into JSON strings so duplicated() works."""
    temp_df = df.copy()
    for col in temp_df.columns:
        temp_df[col] = temp_df[col].apply(
            lambda x: json.dumps(x, sort_keys=True)
            if isinstance(x, (dict, list))
            else x
        )
    return temp_df


def count_duplicates(df):
    return int(_stringify_nested(df).duplicated().sum())


def remove_duplicates(df):
    df = df.copy()

    duplicate_mask = _stringify_nested(df).duplicated()
    logger.info("Duplicate rows found: %d", duplicate_mask.sum())

    return df.loc[~duplicate_mask].copy()


# ------------------------------------------------------------------ cleaning
def clean_text_columns(df):
    """Strip whitespace and convert empty strings to None (NULL in SQL)."""
    df = df.copy()

    for col in df.select_dtypes(include=["object"]).columns:
        df[col] = df[col].apply(
            lambda x: (x.strip() or None) if isinstance(x, str) else x
        )

    return df


def report_missing_values(df):
    missing = df.isnull().sum()
    missing = missing[missing > 0]

    for col, count in missing.items():
        logger.info("Missing values in %s: %d", col, count)

    return df


def convert_date_columns(df):
    df = df.copy()
    df["birthDate"] = pd.to_datetime(df["birthDate"], errors="coerce")
    return df


def _calculate_age(birth_dates):
    today = pd.Timestamp.today().normalize()

    birthday_not_reached = (
        (today.month < birth_dates.dt.month)
        | (
            (today.month == birth_dates.dt.month)
            & (today.day < birth_dates.dt.day)
        )
    ).astype(int)

    return today.year - birth_dates.dt.year - birthday_not_reached


def recalculate_age(df):
    df = df.copy()
    df["calculated_age"] = _calculate_age(df["birthDate"])
    return df


# ---------------------------------------------------------------- flattening
def flatten_hair(df):
    df = df.copy()

    hair_details = df["hair"].apply(pd.Series)

    df["hair_color"] = hair_details["color"]
    df["hair_type"] = hair_details["type"]

    return df


def _flatten_nested(df, column, prefix):
    """Expand a nested dict column into flat columns named <prefix><key>."""
    details = pd.json_normalize(df[column], sep="_").add_prefix(prefix)
    details.index = df.index  # keep rows aligned if the index has gaps
    return pd.concat([df, details], axis=1)


def flatten_address(df):
    return _flatten_nested(df, "address", "address_")


def flatten_bank(df):
    return _flatten_nested(df, "bank", "bank_")


def flatten_company(df):
    return _flatten_nested(df, "company", "company_")


def flatten_crypto(df):
    return _flatten_nested(df, "crypto", "crypto_")


# ---------------------------------------------------------------- validation
def detect_outliers(df, column):
    q1 = df[column].quantile(0.25)
    q3 = df[column].quantile(0.75)
    iqr = q3 - q1

    lower_bound = q1 - 1.5 * iqr
    upper_bound = q3 + 1.5 * iqr

    return (df[column] < lower_bound) | (df[column] > upper_bound)


def validate_emails(df):
    pattern = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
    return ~df["email"].str.match(pattern, na=False)


def validate_phones(df):
    pattern = r"^\+?[\d\s()-]{7,20}$"
    return ~df["phone"].str.match(pattern, na=False)


def validate_blood_groups(df):
    valid_groups = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
    return ~df["bloodGroup"].isin(valid_groups)


def validate_ip_addresses(df):
    def is_valid_ip(ip):
        try:
            ipaddress.ip_address(ip)
            return True
        except ValueError:
            return False

    return ~df["ip"].apply(is_valid_ip)


def validate_birth_dates(df):
    today = pd.Timestamp.today().normalize()
    return df["birthDate"] > today


def validate_age_consistency(df):
    return df["age"] != _calculate_age(df["birthDate"])


def run_validations(df):
    """Run every check and log the result. Rows are flagged, not removed."""
    results = {
        "invalid_emails": validate_emails(df).sum(),
        "invalid_phones": validate_phones(df).sum(),
        "invalid_blood_groups": validate_blood_groups(df).sum(),
        "invalid_ips": validate_ip_addresses(df).sum(),
        "future_birth_dates": validate_birth_dates(df).sum(),
        "inconsistent_ages": validate_age_consistency(df).sum(),
        "height_outliers": detect_outliers(df, "height").sum(),
        "weight_outliers": detect_outliers(df, "weight").sum(),
    }

    for name, value in results.items():
        if value > 0:
            logger.warning("Validation: %s = %d", name, value)
        else:
            logger.info("Validation: %s = 0", name)

    return results


def validate_numeric_columns(df):
    numeric_columns = [
        "age",
        "calculated_age",
        "height",
        "weight",
        "address_coordinates_lat",
        "address_coordinates_lng",
    ]

    for col in numeric_columns:
        logger.info("%s -> min: %s, max: %s", col, df[col].min(), df[col].max())

    logger.info(
        "Validation completed. Rows: %d, Columns: %d", df.shape[0], df.shape[1]
    )
    return df


# -------------------------------------------------------------------- report
def generate_data_quality_report(df):
    report = {
        "total_rows": len(df),
        "total_columns": len(df.columns),
        "missing_values": int(df.isnull().sum().sum()),
        "duplicate_rows": count_duplicates(df),
        "duplicate_ids": int(df["id"].duplicated().sum()),
        "nested_columns": sum(
            df[col].dropna().apply(lambda x: isinstance(x, (dict, list))).any()
            for col in df.columns
        ),
    }

    return pd.DataFrame(list(report.items()), columns=["Metric", "Value"])


# ------------------------------------------------------------------ pipeline
def transform_data(users):
    """Run the full transformation: list of dicts -> clean, flat DataFrame."""
    logger.info("Starting data transformation")

    df = pd.DataFrame(users)

    df = remove_duplicates(df)
    df = clean_text_columns(df)
    df = report_missing_values(df)
    df = convert_date_columns(df)
    df = recalculate_age(df)

    df = flatten_hair(df)
    df = flatten_address(df)
    df = flatten_bank(df)
    df = flatten_company(df)
    df = flatten_crypto(df)
    df = df.drop(columns=NESTED_COLUMNS)
    logger.info("Data flattening completed")

    run_validations(df)
    return validate_numeric_columns(df)
