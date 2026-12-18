import unittest
import pandas as pd
from analytics import (project_month_end, budget_status, monthly_summary,
                       month_report, pie_chart, bar_chart, projection_chart)


def sample_df():
    return pd.DataFrame({
        "id": [1, 2, 3],
        "date": ["2026-12-01", "2026-12-03", "2026-12-05"],
        "amount": [500, 1000, 300],
        "category": ["Food", "Shopping", "Food"],
        "description": ["Lunch", "Clothes", "Snacks"],
        "source": ["manual", "manual", "manual"],
    })


class TestAnalytics(unittest.TestCase):
    def test_projection_example(self):
        self.assertEqual(project_month_end(3000, 10, 30), 9000)

    def test_overspend_flag(self):
        r = budget_status(9000, 8000)
        self.assertEqual(r["status"], "OVERSPEND")
        self.assertEqual(r["overspend"], 1000)

    def test_ok_status(self):
        self.assertEqual(budget_status(5000, 8000)["status"], "OK")

    def test_day_zero_raises(self):
        with self.assertRaises(ValueError):
            project_month_end(100, 0, 30)

    def test_empty_summary(self):
        self.assertTrue(monthly_summary(pd.DataFrame()).empty)

    def test_charts_none_on_empty(self):
        empty = pd.DataFrame(columns=["category", "total"])
        self.assertIsNone(pie_chart(empty))
        self.assertIsNone(bar_chart(empty))

    def test_charts_work_with_one_category(self):
        one = pd.DataFrame({"category": ["Food"], "total": [800]})
        self.assertIsNotNone(pie_chart(one))
        self.assertIsNotNone(bar_chart(one))

    def test_month_report_empty(self):
        r = month_report(pd.DataFrame(), 2026, 12, budget=5000, as_of_day=10)
        self.assertEqual(r["spent"], 0.0)
        self.assertEqual(r["status"], "OK")

    def test_month_report_category_alert(self):
        r = month_report(sample_df(), 2026, 12, budget=5000,
                         as_of_day=10, limits={"Food": 500})
        self.assertEqual(len(r["category_alerts"]), 1)

    def test_invalid_day_raises(self):
        with self.assertRaises(ValueError):
            month_report(sample_df(), 2026, 12, budget=5000, as_of_day=40)

    def test_projection_chart_empty_month(self):
        self.assertIsNone(projection_chart(sample_df(), 2026, 11, 5000))


if __name__ == "__main__":
    unittest.main()