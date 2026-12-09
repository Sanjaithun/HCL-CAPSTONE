"""config.py - all settings in one place (override with environment variables)."""
import os
from pathlib import Path
from urllib.parse import quote_plus

BASE_DIR = Path(__file__).resolve().parent
RAW_DIR = BASE_DIR / "data" / "raw"
OUTPUT_DIR = BASE_DIR / "output"
LOG_DIR = BASE_DIR / "logs"

# --- Database (the warehouse built in Project 1) ---------------------------
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "3306")
DB_NAME = os.getenv("DB_NAME", "retail_dw")
# quote_plus() makes passwords with special characters (@ : / #) safe inside the URL
DB_URL = f"mysql+pymysql://{DB_USER}:{quote_plus(DB_PASSWORD)}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# --- Sources ----------------------------------------------------------------
PRODUCTS_API_URL = os.getenv("PRODUCTS_API_URL", "https://fakestoreapi.com/products")
API_TIMEOUT_SECONDS = 10
API_RETRIES = 3
PRODUCTS_FALLBACK_FILE = RAW_DIR / "products_fallback.json"   # used if the API is down

CUSTOMERS_FILE = RAW_DIR / "customers.csv"
ORDERS_FILE = RAW_DIR / "orders.csv"

# --- Business rules ---------------------------------------------------------
VALID_SEGMENTS = {"Consumer", "Corporate", "Home Office"}
VALID_PAYMENTS = {"Upi", "Card", "Netbanking", "Cash"}
MIN_ORDER_DATE = "2024-01-01"      # must match the dim_date range from Project 1
MAX_ORDER_DATE = "2027-12-31"
