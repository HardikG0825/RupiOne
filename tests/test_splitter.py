import os
import sys
import tempfile
import unittest

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import db
from importer import categorize
from splitter import (
    compute_balances,
    get_balances_from_db,
    settle,
    settlements_text,
)


class TestSplitter(unittest.TestCase):
    def test_shared_rows_use_only_payer_and_amount(self):
        shared_df = pd.DataFrame([
            {"id": 1, "date": "2025-01-10", "description": "Lunch",
             "amount": 600, "paid_by": "hari"},
            {"id": 2, "date": "2025-01-11", "description": "Snacks",
             "amount": 200, "paid_by": "pityesh"},
        ])
        entries = shared_df[["paid_by", "amount"]].itertuples(
            index=False, name=None
        )

        self.assertEqual(
            compute_balances(entries, ["hari", "pityesh"]),
            {"hari": 200.0, "pityesh": -200.0},
        )

    def test_no_shared_rows_gives_zero_balances(self):
        shared_df = pd.DataFrame(
            columns=["id", "date", "description", "amount", "paid_by"]
        )
        entries = shared_df[["paid_by", "amount"]].itertuples(
            index=False, name=None
        )

        self.assertEqual(
            compute_balances(entries, ["hari", "pityesh"]),
            {"hari": 0.0, "pityesh": 0.0},
        )

    def test_balances_sum_to_zero(self):
        entries = [("A", 900), ("B", 300)]
        participants = ["A", "B", "C"]
        balances = compute_balances(entries, participants)
        self.assertAlmostEqual(sum(balances.values()), 0, places=2)

    def test_abc_example(self):
        entries = [("A", 900), ("B", 300)]
        participants = ["A", "B", "C"]
        balances = compute_balances(entries, participants)
        result = settle(balances)
        self.assertEqual(result, [("C", "A", 400.0), ("B", "A", 100.0)])
        self.assertEqual(
            settlements_text(result),
            ["C pays A Rs 400.00", "B pays A Rs 100.00"],
        )

    def test_one_person_paid_everything(self):
        balances = compute_balances([("A", 1200)], ["A", "B", "C", "D"])
        self.assertEqual(balances, {"A": 900.0, "B": -300.0, "C": -300.0, "D": -300.0})
        transfers = settle(balances)
        self.assertEqual(len(transfers), 3)
        self.assertEqual(sum(amt for _, _, amt in transfers), 900.0)

    def test_equal_payments_need_no_transfers(self):
        balances = compute_balances([("A", 500), ("B", 500)], ["A", "B"])
        self.assertEqual(balances, {"A": 0.0, "B": 0.0})
        self.assertEqual(settle(balances), [])

    def test_rounding_three_way_split(self):
        balances = compute_balances([("A", 100)], ["A", "B", "C"])
        self.assertLessEqual(abs(round(sum(balances.values()), 2)), 0.01)
        transfers = settle(balances)
        self.assertTrue(all(amt >= 0.01 for _, _, amt in transfers))

    def test_invalid_participants_and_payer_raise(self):
        with self.assertRaises(ValueError):
            compute_balances([("A", 100)], ["A"])
        with self.assertRaises(ValueError):
            compute_balances([("A", 100)], ["A", "A"])
        with self.assertRaises(ValueError):
            compute_balances([("Z", 100)], ["A", "B"])
        with self.assertRaises(ValueError):
            compute_balances([("A", -50)], ["A", "B"])

    def test_get_balances_from_db_user_isolation(self):
        fd, path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        old_file = db.DB_FILE
        try:
            db.DB_FILE = path
            db.init_db()
            db.add_shared("2025-01-10", "Wifi", 600, "A", user="anita")
            db.add_shared("2025-01-10", "Gas", 900, "B", user="rahul")
            bal_anita = get_balances_from_db(["A", "B"], user="anita")
            bal_rahul = get_balances_from_db(["A", "B"], user="rahul")
            self.assertEqual(bal_anita, {"A": 300.0, "B": -300.0})
            self.assertEqual(bal_rahul, {"A": -450.0, "B": 450.0})
        finally:
            db.DB_FILE = old_file
            if os.path.exists(path):
                os.remove(path)


class TestValidation(unittest.TestCase):
    def test_negative_amount(self):
        with self.assertRaises(ValueError):
            db.validate_expense(-50, "Food", "2025-01-15")

    def test_zero_amount(self):
        with self.assertRaises(ValueError):
            db.validate_expense(0, "Food", "2025-01-15")

    def test_bad_date(self):
        with self.assertRaises(ValueError):
            db.validate_expense(100, "Food", "15-01-2025")

    def test_empty_category(self):
        with self.assertRaises(ValueError):
            db.validate_expense(100, "", "2025-01-15")


class TestCategorizer(unittest.TestCase):
    def test_swiggy(self):
        self.assertEqual(categorize("UPI-SWIGGY-123"), "Food")

    def test_transport(self):
        self.assertEqual(categorize("PMPML PASS"), "Transport")

    def test_unknown(self):
        self.assertEqual(categorize("random shop"), "Other")


class TestDay3(unittest.TestCase):

    def test_one_person_pays_everything(self):
        balances = compute_balances(
            [("A", 900)],
            ["A", "B", "C"]
        )
        self.assertEqual(sum(balances.values()), 0)
        self.assertEqual(balances["A"], 600)

    def test_equal_payments(self):
        balances = compute_balances(
            [("A", 300), ("B", 300), ("C", 300)],
            ["A", "B", "C"]
        )
        self.assertEqual(balances, {
            "A": 0, "B": 0, "C": 0
        })

    def test_unknown_payer(self):
        with self.assertRaises(ValueError):
            compute_balances(
                [("D", 100)],
                ["A", "B", "C"]
            )

    def test_duplicate_participants(self):
        with self.assertRaises(ValueError):
            compute_balances(
                [("A", 100)],
                ["A", "A", "B"]
            )


if __name__ == "__main__":
    unittest.main()