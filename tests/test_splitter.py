import unittest
import db
from importer import categorize
from splitter import compute_balances, settle


class TestSplitter(unittest.TestCase):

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

        expected = [
            ("C", "A", 400.0),
            ("B", "A", 100.0)
        ]

        self.assertEqual(result, expected)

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


if __name__ == "__main__":
    unittest.main()
    
