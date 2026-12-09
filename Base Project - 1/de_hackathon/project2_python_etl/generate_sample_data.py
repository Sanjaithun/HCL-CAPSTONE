"""
generate_sample_data.py - creates realistic but DIRTY source files so your
cleaning code has something real to fix.

    python generate_sample_data.py           -> day-1 files
    python generate_sample_data.py --day2    -> also creates *_day2.csv files
                                                (customer moves + new orders)
"""
import argparse
import json
import random
from datetime import date, timedelta

import pandas as pd

import config

random.seed(42)

CITIES = [("Erode", "Tamil Nadu"), ("Coimbatore", "Tamil Nadu"), ("Chennai", "Tamil Nadu"),
          ("Salem", "Tamil Nadu"), ("Bengaluru", "Karnataka"), ("Hyderabad", "Telangana"),
          ("Kochi", "Kerala"), ("Mumbai", "Maharashtra"), ("Pune", "Maharashtra")]
FIRST = ["Arun", "Divya", "Karthik", "Meena", "Rahul", "Sneha", "Vijay", "Anitha",
         "Ishaan", "Priya", "Suresh", "Lakshmi", "Naveen", "Kavya", "Dinesh", "Harini"]
LAST = ["Kumar", "Sri", "R", "S", "Verma", "P", "M", "K", "T", "Raj", "Nair", "Iyer"]
SEGMENTS = ["Consumer", "Corporate", "Home Office"]
PAYMENTS = ["UPI", "Card", "NetBanking", "Cash"]

# Offline fallback for the products API (same shape as fakestoreapi.com)
PRODUCTS = [
    (1, "Backpack, Fits 15 Laptops", "men's clothing", 109.95),
    (2, "Premium Slim Fit T-Shirt", "men's clothing", 22.30),
    (3, "Cotton Jacket", "men's clothing", 55.99),
    (4, "Casual Slim Fit Shirt", "men's clothing", 15.99),
    (5, "Gold Plated Dragon Bracelet", "jewelery", 695.00),
    (6, "Solid Gold Petite Micropave", "jewelery", 168.00),
    (7, "White Gold Plated Princess Ring", "jewelery", 9.99),
    (8, "Pierced Owl Rose Gold Earrings", "jewelery", 10.99),
    (9, "WD 2TB Portable Hard Drive", "electronics", 64.00),
    (10, "SanDisk 1TB SSD", "electronics", 109.00),
    (11, "Silicon Power 256GB SSD", "electronics", 109.00),
    (12, "WD 4TB Gaming Drive", "electronics", 114.00),
    (13, "Acer 21.5 inch Monitor", "electronics", 599.00),
    (14, "Samsung 49 inch Curved Monitor", "electronics", 999.99),
    (15, "Women's 3-in-1 Snowboard Jacket", "women's clothing", 56.99),
    (16, "Women's Faux Leather Moto Jacket", "women's clothing", 29.95),
    (17, "Rain Jacket Windbreaker", "women's clothing", 39.99),
    (18, "Short Sleeve Boat Neck Top", "women's clothing", 9.85),
    (19, "Opna Short Sleeve Moisture Top", "women's clothing", 7.95),
    (20, "DANVOUY Casual T-Shirt", "women's clothing", 12.99),
]


def make_customers(n=200):
    rows = []
    for cid in range(1, n + 1):
        city, state = random.choice(CITIES)
        name = f"{random.choice(FIRST)} {random.choice(LAST)}"
        rows.append({
            "customer_id": cid,
            "customer_name": name,
            "email": f"{name.split()[0].lower()}{cid}@mail.com",
            "city": city, "state": state,
            "segment": random.choice(SEGMENTS),
        })
    df = pd.DataFrame(rows)

    # ---- inject dirt on purpose ----
    df.loc[3, "customer_name"] = "   arun   KUMAR  "            # spaces + wrong case
    df.loc[10, "segment"] = "consumer "                          # case + trailing space
    df.loc[15, "segment"] = "CORPORATE"
    df.loc[20, "email"] = None                                   # missing email
    df.loc[25, "email"] = "not-an-email"                         # invalid email
    df.loc[30, "email"] = "  DIVYA30@MAIL.COM "                  # spaces + upper case
    df.loc[40, "segment"] = "Unknown Seg"                        # not a valid segment
    df = pd.concat([df, df.sample(5, random_state=1)], ignore_index=True)  # 5 duplicates
    return df


def make_orders(customers, start=date(2025, 1, 1), end=date(2026, 11, 30),
                n_orders=1500, first_order_id=10001):
    rows = []
    span = (end - start).days
    for i in range(n_orders):
        oid = first_order_id + i
        odate = start + timedelta(days=random.randint(0, span))
        cid = random.randint(1, int(customers["customer_id"].max()))
        pay = random.choice(PAYMENTS)
        for line in range(1, random.randint(1, 3) + 1):
            rows.append({
                "order_id": oid, "order_line_no": line,
                "order_date": odate.isoformat(), "customer_id": cid,
                "product_id": random.randint(1, 20),
                "quantity": random.randint(1, 5),
                "discount_pct": random.choice([0, 0, 0, 5, 10, 15]),
                "payment_method": pay,
            })
    df = pd.DataFrame(rows)

    # ---- inject dirt on purpose ----
    df.loc[5, "order_date"] = "2025-13-45"          # impossible date
    df.loc[6, "order_date"] = "not a date"
    df.loc[7, "quantity"] = 0                        # zero quantity
    df.loc[8, "quantity"] = -3                       # negative quantity
    df.loc[9, "quantity"] = None                     # missing quantity
    df.loc[10, "discount_pct"] = 150                 # discount over 100
    df.loc[11, "product_id"] = 999                   # product does not exist
    df.loc[12, "customer_id"] = 9999                 # customer does not exist (kept -> Unknown member)
    df.loc[13, "payment_method"] = " upi "           # spaces + case
    df.loc[14, "payment_method"] = "Bitcoin"         # not an allowed method
    df = pd.concat([df, df.sample(10, random_state=2)], ignore_index=True)  # duplicate lines
    return df


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--day2", action="store_true", help="also create day-2 files")
    args = parser.parse_args()

    config.RAW_DIR.mkdir(parents=True, exist_ok=True)

    customers = make_customers()
    orders = make_orders(customers)
    customers.to_csv(config.RAW_DIR / "customers.csv", index=False)
    orders.to_csv(config.RAW_DIR / "orders.csv", index=False)

    with open(config.PRODUCTS_FALLBACK_FILE, "w", encoding="utf-8") as f:
        json.dump([{"id": p[0], "title": p[1], "category": p[2], "price": p[3]}
                   for p in PRODUCTS], f, indent=2)
    print(f"Day-1 files written to {config.RAW_DIR}")

    if args.day2:
        c2 = customers.copy()
        # 10 customers move to a new city (SCD2 will create new versions)
        for idx in range(100, 110):
            city, state = random.choice(CITIES)
            c2.loc[idx, ["city", "state"]] = [city, state]
        c2.to_csv(config.RAW_DIR / "customers_day2.csv", index=False)

        # old orders again + 300 brand-new orders (incremental load must add only the new)
        new_orders = make_orders(customers, start=date(2026, 12, 1), end=date(2026, 12, 31),
                                 n_orders=300, first_order_id=20001)
        new_orders = new_orders.iloc[20:]            # skip the injected-dirt rows
        pd.concat([orders, new_orders]).to_csv(config.RAW_DIR / "orders_day2.csv", index=False)
        print("Day-2 files written (customers_day2.csv, orders_day2.csv)")


if __name__ == "__main__":
    main()
