import logging

import requests

logger = logging.getLogger("ETL")

API_URL = "https://dummyjson.com/users"


def extract_data(url=API_URL, timeout=20):
    """Fetch users from the API and return them as a list of dicts."""
    logger.info("Starting data extraction")

    try:
        response = requests.get(url, timeout=timeout)
        logger.info("API response status: %s", response.status_code)
        response.raise_for_status()
    except requests.RequestException:
        logger.exception("Failed to extract data from %s", url)
        raise

    users = response.json()["users"]

    logger.info("Successfully extracted %d users", len(users))
    return users
