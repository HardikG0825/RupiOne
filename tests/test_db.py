"""Unit tests for db.py. Uses a temporary database, so real data is safe."""

"""Unit tests for db.py. Uses a temporary database, so real data is safe."""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import db


class TestDB(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self.old_file = db.DB_FILE
        db.DB_FILE = self.path
        db.init_db()

    def tearDown(self):
        db.DB_FILE = self.old_file
        os.remove(self.path)

    def test_add_and_read(self):
        new_id = db.add_expense("2025-01-15", 250, "Food", "Lunch")
        self.assertIsNotNone(new_id)
        df = db.get_expenses()
        self.assertEqual(len(df), 1)
        self.assertEqual(df.iloc[0]["category"], "Food")

    def test_bad_inputs_rejected(self):
        bad = [
            (-5, "Food", "2025-01-15"),
            (0, "Food", "2025-01-15"),
            ("abc", "Food", "2025-01-15"),
            (100, "   ", "2025-01-15"),
            (100, "Food", "15-01-2025"),
        ]
        for amount, category, date in bad:
            with self.assertRaises(ValueError):
                db.add_expense(date, amount, category)

    def test_duplicate_returns_none(self):
        self.assertIsNotNone(db.add_expense("2025-01-15", 250, "Food", "Lunch"))
        self.assertIsNone(db.add_expense("2025-01-15", 250, "Food", "Lunch"))
        self.assertEqual(len(db.get_expenses()), 1)

    def test_empty_database_has_columns(self):
        df = db.get_expenses()
        self.assertTrue(df.empty)
        self.assertEqual(
            list(df.columns),
            ["id", "date", "amount", "category", "description", "source"],
        )

    def test_month_filter(self):
        db.add_expense("2025-01-15", 100, "Food", "A")
        db.add_expense("2025-02-10", 200, "Food", "B")
        self.assertEqual(len(db.get_expenses("2025-01")), 1)
        self.assertEqual(len(db.get_expenses("2025-02")), 1)
        self.assertEqual(len(db.get_expenses("2025-03")), 0)

    def test_update_and_delete(self):
        new_id = db.add_expense("2025-01-15", 100, "Food", "A")
        self.assertTrue(db.update_expense(new_id, amount=150))
        self.assertEqual(db.get_expenses().iloc[0]["amount"], 150)
        with self.assertRaises(ValueError):
            db.update_expense(new_id, amount=-1)
        self.assertFalse(db.update_expense(999, amount=10))
        self.assertTrue(db.delete_expense(new_id))
        self.assertFalse(db.delete_expense(new_id))

    def test_apostrophe_is_safe(self):
        text = "Joe's 'cafe'; DROP TABLE expenses;--"
        self.assertIsNotNone(db.add_expense("2025-01-15", 50, "Food", text))
        self.assertEqual(db.get_expenses().iloc[0]["description"], text)

    def test_shared(self):
        self.assertIsNotNone(db.add_shared("2025-01-20", "Groceries", 800, "Hardik"))
        self.assertIsNone(db.add_shared("2025-01-20", "Groceries", 800, "Hardik"))
        with self.assertRaises(ValueError):
            db.add_shared("2025-01-20", "Gas", 100, "  ")
        self.assertEqual(len(db.get_shared()), 1)

    def test_export_csv(self):
        db.add_expense("2025-01-15", 100, "Food", "A")
        text = db.export_csv(db.get_expenses())
        self.assertTrue(text.startswith("id,date,amount,category"))


if __name__ == "__main__":
    unittest.main()