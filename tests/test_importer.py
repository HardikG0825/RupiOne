import io
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import db
from importer import categorize, import_csv

HEADER = "Date,Description,Debit,Credit,Balance\n"


class TestImporter(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self.old_file = db.DB_FILE
        db.DB_FILE = self.path
        db.init_db()

    def tearDown(self):
        db.DB_FILE = self.old_file
        if os.path.exists(self.path):
            os.remove(self.path)

    def test_duplicate_skipped(self):
        csv_text = HEADER + "15-01-2025,UPI-SWIGGY-1,250,,9750\n"
        first = import_csv(io.StringIO(csv_text))
        second = import_csv(io.StringIO(csv_text))
        self.assertEqual(first["added"], 1)
        self.assertEqual(second["added"], 0)
        self.assertEqual(second["duplicates"], 1)

    def test_credit_skipped(self):
        csv_text = HEADER + "01-01-2025,SALARY CREDIT,,30000,40000\n"
        result = import_csv(io.StringIO(csv_text))
        self.assertEqual(result["skipped_credits"], 1)
        self.assertEqual(result["added"], 0)
        self.assertEqual(len(db.get_expenses()), 0)

    def test_bad_rows_go_to_errors(self):
        csv_text = (
            HEADER
            + "not-a-date,UPI-SWIGGY-1,250,,9750\n"
            + "15-01-2025,UPI-UBER-2,-50,,9700\n"
        )
        result = import_csv(io.StringIO(csv_text))
        self.assertEqual(result["added"], 0)
        self.assertEqual(len(result["errors"]), 2)

    def test_import_isolated_per_user(self):
        csv_text = HEADER + "15-01-2025,UPI-SWIGGY-1,250,,9750\n"
        r_anita = import_csv(io.StringIO(csv_text), user="anita")
        r_rahul = import_csv(io.StringIO(csv_text), user="rahul")
        r_anita_again = import_csv(io.StringIO(csv_text), user="anita")
        self.assertEqual(r_anita["added"], 1)
        self.assertEqual(r_rahul["added"], 1)
        self.assertEqual(r_anita_again["duplicates"], 1)
        self.assertEqual(len(db.get_expenses(user="anita")), 1)
        self.assertEqual(len(db.get_expenses(user="rahul")), 1)

    def test_missing_columns_and_empty_csv(self):
        missing = import_csv(io.StringIO("Date,Description\n15-01-2025,Test\n"))
        empty = import_csv(io.StringIO(""))
        self.assertEqual(len(missing["errors"]), 1)
        self.assertIn("Missing columns", missing["errors"][0])
        self.assertEqual(len(empty["errors"]), 1)

    def test_formatted_currency_and_commas_parsed(self):
        csv_text = HEADER + '15-01-2025,AMAZON ORDER,"₹1,250.50",,8749.50\n'
        result = import_csv(io.StringIO(csv_text))
        self.assertEqual(result["added"], 1)
        self.assertEqual(db.get_expenses().iloc[0]["amount"], 1250.5)

    def test_sample_statement_csv(self):
        sample_path = os.path.join(ROOT, "sample_data", "statement.csv")
        if not os.path.exists(sample_path):
            self.skipTest("sample_data/statement.csv not found")
        with open(sample_path, "rb") as fh:
            result = import_csv(fh)
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["skipped_credits"], 4)
        self.assertEqual(result["duplicates"], 1)
        self.assertGreater(result["added"], 30)

    def test_word_boundary_categorization(self):
        self.assertEqual(categorize("COCA COLA DRINK"), "Other")
        self.assertEqual(categorize("OLA CAB RIDE"), "Transport")


if __name__ == "__main__":
    unittest.main()