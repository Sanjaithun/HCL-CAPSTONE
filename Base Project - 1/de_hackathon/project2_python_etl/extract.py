"""extract.py - EXTRACT step: read CSV files and call the products REST API."""
import json
import time

import pandas as pd
import requests

import config
from logger_setup import get_logger

log = get_logger()


def read_csv_file(path) -> pd.DataFrame:
    """Read a CSV file. Everything is read as text first; types are fixed in transform."""
    try:
        df = pd.read_csv(path, dtype=str, keep_default_na=True)
    except FileNotFoundError:
        log.error("File not found: %s  (run generate_sample_data.py first)", path)
        raise
    log.info("Extracted %d rows from %s", len(df), path)
    return df


def fetch_products() -> pd.DataFrame:
    """Call the REST API with retries. If the API is unreachable, use the local fallback file."""
    records = None
    for attempt in range(1, config.API_RETRIES + 1):
        try:
            resp = requests.get(config.PRODUCTS_API_URL, timeout=config.API_TIMEOUT_SECONDS)
            resp.raise_for_status()                 # raises on 4xx / 5xx
            records = resp.json()
            log.info("API call OK (attempt %d): %d products", attempt, len(records))
            break
        except (requests.RequestException, ValueError) as exc:
            log.warning("API attempt %d/%d failed: %s", attempt, config.API_RETRIES, exc)
            time.sleep(2 ** attempt * 0.1)          # small exponential back-off

    if records is None:
        log.warning("API unavailable - using fallback file %s", config.PRODUCTS_FALLBACK_FILE)
        with open(config.PRODUCTS_FALLBACK_FILE, encoding="utf-8") as f:
            records = json.load(f)

    df = pd.DataFrame(records)
    return df[["id", "title", "category", "price"]].rename(columns={
        "id": "product_id", "title": "product_name", "price": "unit_price"})
