
import pandas as pd
import sqlite3
import zipfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
INPUT_FILE = BASE_DIR / "dataset" / "data.csv"
DATABASE = BASE_DIR / "sales.db"

REQUIRED_COLUMNS = [
    "order_id", "date", "product", "category",
    "region", "quantity", "price"
]


# 1. EXTRACT
def extract_data():
    print("\n[1/3] Extracting data...")

    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Dataset not found: {INPUT_FILE}")

    if zipfile.is_zipfile(INPUT_FILE):
        df = pd.read_excel(INPUT_FILE, engine="openpyxl")
    else:
        df = pd.read_csv(
            INPUT_FILE,
            encoding="utf-8-sig",
            sep=",",
            engine="python"
        )

        # Fix files where Pandas reads the entire CSV as one column
        if len(df.columns) == 1 and "," in str(df.columns[0]):

            print("Fixing CSV column separation...")

            # Preserve the original header
            headers = str(df.columns[0]).split(",")

            # Split each data row separately
            df = df.iloc[:, 0].astype(str).str.split(",", expand=True)

            # Assign the original header
            df.columns = headers

    # Clean column names
    df.columns = (
        df.columns.astype(str)
        .str.strip()
        .str.lower()
        .str.replace(" ", "_")
    )

    print("Extraction successful!")
    print("Total rows:", len(df))
    print("Columns:", df.columns.tolist())

    return df


# 2. TRANSFORM
def transform_data(df):
    print("\n[2/3] Transforming data...")

    missing = [
        col for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing columns: {missing}\n"
            f"Available columns: {df.columns.tolist()}"
        )

    # Remove duplicate orders
    df = df.drop_duplicates(subset=["order_id"]).copy()

    # Remove missing values
    df = df.dropna(subset=REQUIRED_COLUMNS)

    # Clean text fields
    for col in ["product", "category", "region"]:
        df[col] = df[col].astype(str).str.strip()

    # Convert numeric values
    df["quantity"] = pd.to_numeric(
        df["quantity"], errors="coerce"
    )

    df["price"] = pd.to_numeric(
        df["price"], errors="coerce"
    )

    # Convert dates
    df["date"] = pd.to_datetime(
        df["date"], errors="coerce"
    )

    # Remove invalid records
    df = df.dropna(
        subset=["quantity", "price", "date"]
    )

    df = df[
        (df["quantity"] > 0) &
        (df["price"] >= 0)
    ].copy()

    # Calculate revenue
    df["revenue"] = df["quantity"] * df["price"]

    print("Transformation successful!")
    print("Clean records:", len(df))

    return df


# 3. LOAD
def load_data(df):
    print("\n[3/3] Loading data into SQLite...")

    with sqlite3.connect(DATABASE) as connection:
        df.to_sql(
            "sales",
            connection,
            if_exists="replace",
            index=False
        )

    print("Database loaded successfully!")
    print("Database location:", DATABASE)


# MAIN PIPELINE
def run_etl():
    print("=" * 45)
    print("       SALES DATA ETL PIPELINE")
    print("=" * 45)

    df = extract_data()
    df = transform_data(df)
    load_data(df)

    print("\n" + "=" * 45)
    print("ETL PIPELINE COMPLETED SUCCESSFULLY!")
    print("=" * 45)

    print("\nProcessed data:")
    print(df.head().to_string(index=False))


if __name__ == "__main__":
    try:
        run_etl()
    except Exception as error:
        print("\nETL PIPELINE FAILED:", error)
        raise
