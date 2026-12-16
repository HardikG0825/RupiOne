import io
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import db
from importer import import_csv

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


if __name__ == "__main__":
    unittest.main()