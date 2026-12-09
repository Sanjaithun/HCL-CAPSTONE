"""
transform.py - TRANSFORM step: clean, standardise and validate.

Every function returns TWO DataFrames:  (clean_rows, rejected_rows)
Rejected rows get a 'reject_reason' column and are saved for review instead of
silently disappearing.
"""
import re

import pandas as pd

import config
from logger_setup import get_logger

log = get_logger()
EMAIL_RE = re.compile(r"^[\w.+-]+@[\w-]+\.[\w.-]+$")


# ---------------------------------------------------------------- helpers ---
def is_valid_email(value) -> bool:
    return isinstance(value, str) and bool(EMAIL_RE.match(value))


def _reject(df: pd.DataFrame, mask: pd.Series, reason: str):
    """Split df into (kept, rejected) using a boolean mask of rows to reject."""
    rejected = df[mask].copy()
    rejected["reject_reason"] = reason
    return df[~mask].copy(), rejected


# --------------------------------------------------------------- customers ---
def clean_customers(df: pd.DataFrame):
    df = df.copy()
    rejects = []

    df["customer_id"] = pd.to_numeric(df["customer_id"], errors="coerce")
    df, rej = _reject(df, df["customer_id"].isna(), "invalid customer_id")
    rejects.append(rej)
    df["customer_id"] = df["customer_id"].astype(int)

    df["customer_name"] = (df["customer_name"].str.strip()
                           .str.replace(r"\s+", " ", regex=True).str.title())
    df["city"] = df["city"].str.strip().str.title()
    df["state"] = df["state"].str.strip().str.title()
    df["email"] = df["email"].str.strip().str.lower()
    df["segment"] = df["segment"].str.strip().str.title()

    df, rej = _reject(df, df["customer_name"].isna() | (df["customer_name"] == ""),
                      "missing customer_name")
    rejects.append(rej)

    # invalid / missing e-mail -> keep the customer, but store NULL (a warning, not a reject)
    bad_email = ~df["email"].apply(is_valid_email)
    log.warning("customers: %d rows with missing/invalid email set to NULL", bad_email.sum())
    df.loc[bad_email, "email"] = None

    # unknown segment -> 'Unknown'
    bad_seg = ~df["segment"].isin(config.VALID_SEGMENTS)
    log.warning("customers: %d rows with unknown segment set to 'Unknown'", bad_seg.sum())
    df.loc[bad_seg, "segment"] = "Unknown"

    # duplicates: keep the last occurrence of each customer_id
    dup = df.duplicated(subset="customer_id", keep="last")
    df, rej = _reject(df, dup, "duplicate customer_id")
    rejects.append(rej)

    clean = df[["customer_id", "customer_name", "email", "city", "state", "segment"]]
    return clean.reset_index(drop=True), pd.concat(rejects, ignore_index=True)


# ---------------------------------------------------------------- products ---
def clean_products(df: pd.DataFrame):
    df = df.copy()
    rejects = []

    df["product_id"] = pd.to_numeric(df["product_id"], errors="coerce")
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")
    df, rej = _reject(df, df["product_id"].isna(), "invalid product_id")
    rejects.append(rej)
    df, rej = _reject(df, df["unit_price"].isna() | (df["unit_price"] < 0), "invalid unit_price")
    rejects.append(rej)

    df["product_id"] = df["product_id"].astype(int)
    df["product_name"] = df["product_name"].str.strip().str.slice(0, 200)
    df["category"] = df["category"].str.strip().str.title()
    df["unit_price"] = df["unit_price"].round(2)

    df, rej = _reject(df, df.duplicated(subset="product_id", keep="last"), "duplicate product_id")
    rejects.append(rej)

    clean = df[["product_id", "product_name", "category", "unit_price"]]
    return clean.reset_index(drop=True), pd.concat(rejects, ignore_index=True)


# ------------------------------------------------------------------ orders ---
def clean_orders(df: pd.DataFrame, valid_product_ids: set):
    df = df.copy()
    rejects = []

    # --- types ---
    for col in ["order_id", "order_line_no", "customer_id", "product_id", "quantity"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["discount_pct"] = pd.to_numeric(df["discount_pct"], errors="coerce").fillna(0)
    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce", format="%Y-%m-%d")

    # --- reject rules (each rule is evaluated on the rows that are still left) ---
    rules = [
        (lambda d: d["order_id"].isna() | d["order_line_no"].isna(), "missing order_id / line no"),
        (lambda d: d["order_date"].isna(), "invalid order_date"),
        (lambda d: d["quantity"].isna() | (d["quantity"] <= 0), "invalid quantity"),
        (lambda d: ~d["discount_pct"].between(0, 100), "discount_pct out of range"),
        (lambda d: ~d["product_id"].isin(valid_product_ids), "unknown product_id"),
    ]
    for rule, reason in rules:
        df, rej = _reject(df, rule(df), reason)
        if len(rej):
            log.warning("orders: rejected %d rows -> %s", len(rej), reason)
        rejects.append(rej)

    df, rej = _reject(df, (df["order_date"] < config.MIN_ORDER_DATE) |
                          (df["order_date"] > config.MAX_ORDER_DATE),
                      "order_date outside warehouse calendar")
    rejects.append(rej)

    # --- standardise ---
    df["payment_method"] = df["payment_method"].str.strip().str.title()
    bad_pay = ~df["payment_method"].isin(config.VALID_PAYMENTS)
    df.loc[bad_pay, "payment_method"] = "Other"
    df["payment_method"] = df["payment_method"].replace({"Upi": "UPI", "Netbanking": "NetBanking"})

    # --- duplicates on the grain (order_id + line) ---
    dup = df.duplicated(subset=["order_id", "order_line_no"], keep="first")
    df, rej = _reject(df, dup, "duplicate order line")
    rejects.append(rej)

    for col in ["order_id", "order_line_no", "customer_id", "product_id", "quantity"]:
        df[col] = df[col].astype(int)
    df["order_date"] = df["order_date"].dt.date

    clean = df[["order_id", "order_line_no", "order_date", "customer_id",
                "product_id", "quantity", "discount_pct", "payment_method"]]
    return clean.reset_index(drop=True), pd.concat(rejects, ignore_index=True)
