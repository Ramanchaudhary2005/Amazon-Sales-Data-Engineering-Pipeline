import os
import logging
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Base Project Directories
SRC_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SRC_DIR.parent

DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
CLEANED_DATA_DIR = DATA_DIR / "cleaned"
PROCESSED_DATA_DIR = DATA_DIR / "processed"

REPORTS_DIR = PROJECT_ROOT / "reports"
LOGS_DIR = PROJECT_ROOT / "logs"
SQL_DIR = PROJECT_ROOT / "sql"

# Create directories if they do not exist
for directory in [RAW_DATA_DIR, CLEANED_DATA_DIR, PROCESSED_DATA_DIR, REPORTS_DIR, LOGS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# File Paths
RAW_CSV_PATH = RAW_DATA_DIR / "Amazon Sale Report.csv"
CLEANED_CSV_PATH = CLEANED_DATA_DIR / "cleaned_sales.csv"
PROCESSED_CSV_PATH = PROCESSED_DATA_DIR / "transformed_sales.csv"
INVALID_RECORDS_PATH = REPORTS_DIR / "invalid_records.csv"
PIPELINE_LOG_PATH = LOGS_DIR / "pipeline.log"

# Database Configuration
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", 3306))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "root")
DB_NAME = os.getenv("DB_NAME", "amazon_sales_analytics")

# Logging Configuration Setup
def setup_logging():
    """Sets up standard pipeline logging configuration to log to both file and console."""
    # Create logger
    logger = logging.getLogger("amazon_sales_etl")
    logger.setLevel(logging.INFO)

    # Check if handlers already exist to avoid duplicates
    if logger.handlers:
        return logger

    # Log Format
    formatter = logging.Formatter(
        "%(asctime)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # File Handler
    file_handler = logging.FileHandler(PIPELINE_LOG_PATH, encoding="utf-8")
    file_handler.setFormatter(formatter)
    file_handler.setLevel(logging.INFO)
    logger.addHandler(file_handler)

    # Console Handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.INFO)
    logger.addHandler(console_handler)

    return logger

logger = setup_logging()
