"""Run from the project folder:  python -m unittest discover -s tests -v"""
import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import transform  # noqa: E402


class TestCustomers(unittest.TestCase):
    def setUp(self):
        self.raw = pd.DataFrame({
            "customer_id": ["1", "2", "2", "x"],
            "customer_name": ["  arun   KUMAR ", "Divya Sri", "Divya Sri", "Bad Row"],
            "email": ["  ARUN@MAIL.COM ", "not-an-email", "div@mail.com", "b@mail.com"],
            "city": ["erode", "Chennai", "Chennai", "Salem"],
            "state": ["Tamil Nadu"] * 4,
            "segment": ["consumer ", "WEIRD", "Corporate", "Consumer"],
        })
        self.clean, self.rejects = transform.clean_customers(self.raw)

    def test_bad_id_and_duplicate_rejected(self):
        self.assertEqual(len(self.clean), 2)
        self.assertEqual(len(self.rejects), 2)

    def test_text_standardised(self):
        row = self.clean[self.clean.customer_id == 1].iloc[0]
        self.assertEqual(row.customer_name, "Arun Kumar")
        self.assertEqual(row.email, "arun@mail.com")
        self.assertEqual(row.city, "Erode")
        self.assertEqual(row.segment, "Consumer")

    def test_last_duplicate_kept(self):
        row = self.clean[self.clean.customer_id == 2].iloc[0]
        self.assertEqual(row.email, "div@mail.com")


class TestOrders(unittest.TestCase):
    def make(self, **overrides):
        base = {"order_id": "1", "order_line_no": "1", "order_date": "2025-05-01",
                "customer_id": "7", "product_id": "3", "quantity": "2",
                "discount_pct": "10", "payment_method": " upi "}
        base.update(overrides)
        return pd.DataFrame([base])

    def run_clean(self, **overrides):
        return transform.clean_orders(self.make(**overrides), {1, 2, 3})

    def test_valid_row_passes_and_payment_standardised(self):
        clean, rej = self.run_clean()
        self.assertEqual(len(clean), 1)
        self.assertEqual(clean.iloc[0].payment_method, "UPI")
        self.assertEqual(len(rej), 0)

    def test_bad_date_rejected(self):
        clean, rej = self.run_clean(order_date="2025-13-45")
        self.assertEqual(len(clean), 0)
        self.assertEqual(rej.iloc[0].reject_reason, "invalid order_date")

    def test_non_positive_quantity_rejected(self):
        for q in ["0", "-3", None]:
            clean, _ = self.run_clean(quantity=q)
            self.assertEqual(len(clean), 0, f"quantity={q} should be rejected")

    def test_unknown_product_rejected(self):
        clean, rej = self.run_clean(product_id="999")
        self.assertEqual(len(clean), 0)
        self.assertEqual(rej.iloc[0].reject_reason, "unknown product_id")

    def test_unknown_customer_is_kept(self):
        clean, _ = self.run_clean(customer_id="9999")      # the warehouse maps it to -1
        self.assertEqual(len(clean), 1)

    def test_unknown_payment_becomes_other(self):
        clean, _ = self.run_clean(payment_method="Bitcoin")
        self.assertEqual(clean.iloc[0].payment_method, "Other")


class TestEmailValidator(unittest.TestCase):
    def test_cases(self):
        self.assertTrue(transform.is_valid_email("a.b@x.com"))
        self.assertFalse(transform.is_valid_email("nope"))
        self.assertFalse(transform.is_valid_email(None))


if __name__ == "__main__":
    unittest.main()
