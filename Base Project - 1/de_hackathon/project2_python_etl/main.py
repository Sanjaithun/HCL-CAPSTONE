"""
main.py - runs the whole pipeline:  EXTRACT -> TRANSFORM -> LOAD -> WAREHOUSE ETL

    python main.py
    python main.py --customers data/raw/customers_day2.csv --orders data/raw/orders_day2.csv
"""
import argparse
import sys
import time

import config
import extract
import load
import transform
from logger_setup import get_logger

log = get_logger()


def run(customers_file, orders_file) -> None:
    start = time.time()
    log.info("========== PIPELINE START ==========")

    # 1. EXTRACT
    raw_customers = extract.read_csv_file(customers_file)
    raw_orders = extract.read_csv_file(orders_file)
    raw_products = extract.fetch_products()

    # 2. TRANSFORM
    customers, rej_c = transform.clean_customers(raw_customers)
    products, rej_p = transform.clean_products(raw_products)
    orders, rej_o = transform.clean_orders(raw_orders, set(products["product_id"]))
    log.info("customers: %d -> %d clean | products: %d -> %d clean | orders: %d -> %d clean",
             len(raw_customers), len(customers), len(raw_products), len(products),
             len(raw_orders), len(orders))

    # 3. LOAD (staging) + run the warehouse stored procedures
    engine = load.get_engine()
    load.load_to_staging(engine, "stg_customers", customers)
    load.load_to_staging(engine, "stg_products", products)
    load.load_to_staging(engine, "stg_orders", orders)
    load.run_warehouse_etl(engine)

    load.save_rejects({"customers": rej_c, "products": rej_p, "orders": rej_o})
    log.info("========== PIPELINE DONE in %.1fs ==========", time.time() - start)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--customers", default=str(config.CUSTOMERS_FILE))
    parser.add_argument("--orders", default=str(config.ORDERS_FILE))
    args = parser.parse_args()
    try:
        run(args.customers, args.orders)
    except Exception:
        log.exception("PIPELINE FAILED")
        sys.exit(1)
