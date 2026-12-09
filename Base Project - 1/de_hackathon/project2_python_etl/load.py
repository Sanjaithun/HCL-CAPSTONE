"""load.py - LOAD step: push clean data to the staging tables, then run the warehouse ETL."""
import pandas as pd
from sqlalchemy import create_engine, text

import config
from logger_setup import get_logger

log = get_logger()


def get_engine():
    return create_engine(config.DB_URL, pool_pre_ping=True)


def load_to_staging(engine, table: str, df: pd.DataFrame) -> int:
    """Truncate a staging table and bulk-insert the clean rows. All-or-nothing."""
    with engine.begin() as conn:                       # begin() = transaction
        conn.execute(text(f"TRUNCATE TABLE {table}"))
        df.to_sql(table, conn, if_exists="append", index=False,
                  method="multi", chunksize=1000)
    log.info("Loaded %d rows into %s", len(df), table)
    return len(df)


def run_warehouse_etl(engine) -> None:
    """Call the stored procedure from Project 1 and show what it logged."""
    with engine.begin() as conn:
        conn.execute(text("CALL sp_run_etl()"))
    with engine.connect() as conn:
        rows = conn.execute(text(
            "SELECT proc_name, status, rows_affected, message "
            "FROM etl_log ORDER BY log_id DESC LIMIT 4")).fetchall()
    for r in reversed(rows):
        log.info("warehouse | %-26s | %-7s | rows=%s | %s", *r)
    if any(r[1] == "FAILED" for r in rows):
        raise RuntimeError("Warehouse ETL reported FAILED - check etl_log table")


def save_rejects(rejects: dict) -> None:
    """Write rejected rows to output/rejects_<name>.csv for data-quality review."""
    config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, df in rejects.items():
        if len(df):
            path = config.OUTPUT_DIR / f"rejects_{name}.csv"
            df.to_csv(path, index=False)
            log.info("Saved %d rejected %s rows -> %s", len(df), name, path)
