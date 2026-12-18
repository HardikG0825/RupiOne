"""Unit tests for db.py. Uses a temporary SQLite database, so real data is safe."""

import glob
import os
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import db

ANITA = "anita"
RAHUL = "rahul"


class TestDB(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self.old_file = db.DB_FILE
        self.old_iterations = db._HASH_ITERATIONS
        db.configure(None)
        db.DB_FILE = self.path
        db._HASH_ITERATIONS = 1000  # fast hashing for tests only
        db.init_db()

    def tearDown(self):
        db.DB_FILE = self.old_file
        db._HASH_ITERATIONS = self.old_iterations
        for leftover in glob.glob(self.path + "*"):
            if os.path.exists(leftover):
                os.remove(leftover)

    # ---- expenses ------------------------------------------------------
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
            (float("nan"), "Food", "2025-01-15"),
            (100, "   ", "2025-01-15"),
            (100, "Food", "15-01-2025"),
        ]
        for amount, category, exp_date in bad:
            with self.assertRaises(ValueError):
                db.add_expense(exp_date, amount, category)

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
        with self.assertRaises(ValueError):
            db.get_expenses("2025-1")

    def test_update_and_delete(self):
        new_id = db.add_expense("2025-01-15", 100, "Food", "A")
        self.assertTrue(db.update_expense(new_id, amount=150))
        self.assertEqual(db.get_expenses().iloc[0]["amount"], 150)
        with self.assertRaises(ValueError):
            db.update_expense(new_id, amount=-1)
        self.assertFalse(db.update_expense(999, amount=10))
        self.assertTrue(db.delete_expense(new_id))
        self.assertFalse(db.delete_expense(new_id))

    def test_update_prevents_duplicate(self):
        db.add_expense("2025-01-15", 100, "Food", "Lunch")
        id2 = db.add_expense("2025-01-16", 200, "Food", "Dinner")
        self.assertFalse(
            db.update_expense(id2, date="2025-01-15", amount=100, description="Lunch")
        )

    def test_apostrophe_is_safe(self):
        text = "Joe's 'cafe'; DROP TABLE expenses;--"
        self.assertIsNotNone(db.add_expense("2025-01-15", 50, "Food", text))
        self.assertEqual(db.get_expenses().iloc[0]["description"], text)

    def test_long_description_rejected(self):
        with self.assertRaises(ValueError):
            db.add_expense("2025-01-15", 50, "Food", "x" * 300)

    def test_shared_crud_and_duplicate_check(self):
        sid = db.add_shared("2025-01-20", "Groceries", 800, "Hardik")
        self.assertIsNotNone(sid)
        self.assertIsNone(db.add_shared("2025-01-20", "Groceries", 800, "Hardik"))
        with self.assertRaises(ValueError):
            db.add_shared("2025-01-20", "Gas", 100, "  ")
        self.assertEqual(len(db.get_shared()), 1)
        self.assertTrue(db.update_shared(sid, amount=950))
        self.assertEqual(db.get_shared().iloc[0]["amount"], 950)
        self.assertTrue(db.delete_shared(sid))
        self.assertTrue(db.get_shared().empty)

    def test_export_csv(self):
        db.add_expense("2025-01-15", 100, "Food", "A")
        text = db.export_csv(db.get_expenses())
        self.assertTrue(text.startswith("id,date,amount,category"))

    # ---- per-user data isolation ---------------------------------------
    def test_users_only_see_their_own_expenses(self):
        db.add_expense("2025-01-15", 100, "Food", "A", user=ANITA)
        db.add_expense("2025-01-16", 200, "Food", "B", user=RAHUL)
        self.assertEqual(list(db.get_expenses(user=ANITA)["description"]), ["A"])
        self.assertEqual(list(db.get_expenses(user=RAHUL)["description"]), ["B"])
        self.assertTrue(db.get_expenses().empty)

    def test_same_expense_allowed_for_two_users(self):
        self.assertIsNotNone(db.add_expense("2025-01-15", 100, "Food", "A", user=ANITA))
        self.assertIsNotNone(db.add_expense("2025-01-15", 100, "Food", "A", user=RAHUL))
        self.assertIsNone(db.add_expense("2025-01-15", 100, "Food", "A", user=ANITA))

    def test_user_cannot_change_or_delete_another_users_rows(self):
        new_id = db.add_expense("2025-01-15", 100, "Food", "A", user=ANITA)
        self.assertFalse(db.update_expense(new_id, user=RAHUL, amount=999))
        self.assertFalse(db.delete_expense(new_id, user=RAHUL))
        self.assertEqual(db.get_expenses(user=ANITA).iloc[0]["amount"], 100)

        sid = db.add_shared("2025-01-20", "Gas", 800, "Anita", user=ANITA)
        self.assertFalse(db.update_shared(sid, user=RAHUL, amount=100))
        self.assertFalse(db.delete_shared(sid, user=RAHUL))
        self.assertEqual(len(db.get_shared(user=ANITA)), 1)

    def test_shared_expenses_are_per_user(self):
        db.add_shared("2025-01-20", "Gas", 800, "Anita", user=ANITA)
        self.assertEqual(len(db.get_shared(user=ANITA)), 1)
        self.assertTrue(db.get_shared(user=RAHUL).empty)

    def test_clear_all_only_clears_one_user(self):
        db.add_expense("2025-01-15", 100, "Food", "A", user=ANITA)
        db.add_expense("2025-01-15", 100, "Food", "A", user=RAHUL)
        db.add_shared("2025-01-20", "Gas", 800, "Anita", user=ANITA)
        self.assertEqual(db.clear_all(user=ANITA), 1)
        self.assertTrue(db.get_expenses(user=ANITA).empty)
        self.assertTrue(db.get_shared(user=ANITA).empty)
        self.assertEqual(len(db.get_expenses(user=RAHUL)), 1)

    def test_empty_user_is_rejected(self):
        with self.assertRaises(ValueError):
            db.get_expenses(user="  ")

    # ---- accounts & settings -------------------------------------------
    def test_create_account_and_login(self):
        self.assertEqual(db.create_user("Anita", "secret123", "Anita S"), "anita")
        account = db.authenticate("ANITA", "secret123")
        self.assertEqual(account, {"username": "anita", "display_name": "Anita S"})

    def test_wrong_password_and_unknown_user(self):
        db.create_user("anita", "secret123")
        self.assertIsNone(db.authenticate("anita", "wrong-pass"))
        self.assertIsNone(db.authenticate("nobody", "secret123"))

    def test_duplicate_and_invalid_usernames_rejected(self):
        db.create_user("anita", "secret123")
        for name in ["anita", "ANITA", "ab", "bad name", "local", ""]:
            with self.assertRaises(ValueError):
                db.create_user(name, "secret123")

    def test_short_password_rejected(self):
        with self.assertRaises(ValueError):
            db.create_user("anita", "short")

    def test_password_is_not_stored_in_plain_text(self):
        db.create_user("anita", "secret123")
        conn = db.get_connection()
        try:
            stored = conn.execute(
                "SELECT password_hash FROM users WHERE username = ?", ("anita",)
            ).fetchone()["password_hash"]
        finally:
            conn.close()
        self.assertNotIn("secret123", stored)
        self.assertTrue(stored.startswith("pbkdf2_sha256$"))

    def test_account_locks_after_too_many_wrong_passwords(self):
        db.create_user("anita", "secret123")
        for _ in range(db.MAX_ATTEMPTS):
            self.assertIsNone(db.authenticate("anita", "wrong-pass"))
        with self.assertRaises(ValueError):
            db.authenticate("anita", "secret123")

    def test_change_password(self):
        db.create_user("anita", "secret123")
        with self.assertRaises(ValueError):
            db.change_password("anita", "wrong-pass", "newsecret1")
        db.change_password("anita", "secret123", "newsecret1")
        self.assertIsNone(db.authenticate("anita", "secret123"))
        self.assertIsNotNone(db.authenticate("anita", "newsecret1"))

    def test_user_settings_get_and_update(self):
        db.create_user("anita", "secret123", "Anita")
        settings = db.get_user_settings("anita")
        self.assertEqual(settings["display_name"], "Anita")
        self.assertTrue(db.update_user_settings("anita", "Anita Sharma", 25000))
        updated = db.get_user_settings("anita")
        self.assertEqual(updated["display_name"], "Anita Sharma")
        self.assertEqual(updated["default_budget"], 25000.0)

    def test_data_survives_new_connection_and_reinit(self):
        db.create_user("anita", "secret123")
        db.add_expense("2025-01-15", 100, "Food", "A", user="anita")
        db.init_db()
        self.assertIsNotNone(db.authenticate("anita", "secret123"))
        self.assertEqual(len(db.get_expenses(user="anita")), 1)

    def test_legacy_migration_preserves_data_and_creates_backup(self):
        fd, legacy_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        try:
            conn = sqlite3.connect(legacy_path)
            conn.execute(
                """CREATE TABLE expenses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL,
                    amount REAL NOT NULL,
                    category TEXT NOT NULL,
                    description TEXT DEFAULT '',
                    source TEXT DEFAULT 'manual',
                    user TEXT
                )"""
            )
            conn.execute(
                "INSERT INTO expenses(date, amount, category, description) VALUES ('2025-01-10', 350, 'Food', 'Legacy meal')"
            )
            conn.commit()
            conn.close()

            db.DB_FILE = legacy_path
            db.init_db()

            backups = glob.glob(legacy_path + ".*.bak")
            self.assertEqual(len(backups), 1)
            df = db.get_expenses()
            self.assertEqual(len(df), 1)
            self.assertEqual(df.iloc[0]["description"], "Legacy meal")
            self.assertIsNone(
                db.add_expense("2025-01-10", 350, "Food", "Legacy meal")
            )
        finally:
            db.DB_FILE = self.path
            for leftover in glob.glob(legacy_path + "*"):
                if os.path.exists(leftover):
                    os.remove(leftover)


if __name__ == "__main__":
    unittest.main()