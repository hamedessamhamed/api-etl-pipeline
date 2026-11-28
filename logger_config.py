import logging
import os

LOG_DIR = "logs"
LOG_FILE = os.path.join(LOG_DIR, "etl.log")


def setup_logging():
    """Configure logging to both a file (logs/etl.log) and the console."""
    os.makedirs(LOG_DIR, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.FileHandler(LOG_FILE, encoding="utf-8"),
            logging.StreamHandler(),
        ],
        force=True,
    )
