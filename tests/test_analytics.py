import os
import sys
import unittest

import matplotlib.pyplot as plt
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from analytics import (
    bar_chart,
    budget_status,
    month_report,
    monthly_summary,
    monthly_trend,
    pie_chart,
    project_month_end,
    projection_chart,
    trend_chart,
)


def sample_df():
    return pd.DataFrame({
        "id": [1, 2, 3, 4],
        "date": ["2026-11-15", "2026-12-01", "2026-12-03", "2026-12-05"],
        "amount": [1200, 500, 1000, 300],
        "category": ["Bills", "Food", "Shopping", "Food"],
        "description": ["Wifi", "Lunch", "Clothes", "Snacks"],
        "source": ["manual", "manual", "manual", "manual"],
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

    def test_day_zero_and_negative_inputs_raise(self):
        with self.assertRaises(ValueError):
            project_month_end(100, 0, 30)
        with self.assertRaises(ValueError):
            project_month_end(-10, 5, 30)
        with self.assertRaises(ValueError):
            budget_status(1000, -100)

    def test_empty_summary(self):
        self.assertTrue(monthly_summary(pd.DataFrame()).empty)

    def test_summary_sorted_highest_first(self):
        s = monthly_summary(sample_df())
        self.assertEqual(list(s["category"]), ["Bills", "Shopping", "Food"])
        self.assertEqual(list(s["total"]), [1200, 1000, 800])

    def test_charts_none_on_empty(self):
        empty = pd.DataFrame(columns=["category", "total"])
        self.assertIsNone(pie_chart(empty))
        self.assertIsNone(bar_chart(empty))
        self.assertIsNone(trend_chart(pd.DataFrame()))

    def test_charts_work_with_one_category(self):
        one = pd.DataFrame({"category": ["Food"], "total": [800]})
        f_pie = pie_chart(one)
        f_bar = bar_chart(one)
        self.assertIsNotNone(f_pie)
        self.assertIsNotNone(f_bar)
        plt.close(f_pie)
        plt.close(f_bar)

    def test_month_report_empty(self):
        r = month_report(pd.DataFrame(), 2026, 12, budget=5000, as_of_day=10)
        self.assertEqual(r["spent"], 0.0)
        self.assertEqual(r["remaining"], 5000.0)
        self.assertEqual(r["status"], "OK")

    def test_month_report_category_alert_and_remaining(self):
        r = month_report(
            sample_df(), 2026, 12, budget=5000, as_of_day=10, limits={"Food": 500}
        )
        self.assertEqual(r["spent"], 1800.0)
        self.assertEqual(r["remaining"], 3200.0)
        self.assertEqual(len(r["category_alerts"]), 1)

    def test_invalid_day_raises(self):
        with self.assertRaises(ValueError):
            month_report(sample_df(), 2026, 12, budget=5000, as_of_day=40)

    def test_projection_chart_empty_and_valid_month(self):
        self.assertIsNone(projection_chart(sample_df(), 2026, 10, 5000))
        fig = projection_chart(sample_df(), 2026, 12, 5000)
        self.assertIsNotNone(fig)
        plt.close(fig)

    def test_monthly_trend_and_chart(self):
        trend = monthly_trend(sample_df())
        self.assertEqual(list(trend["month"]), ["2026-11", "2026-12"])
        self.assertEqual(list(trend["total"]), [1200, 1800])
        fig = trend_chart(sample_df())
        self.assertIsNotNone(fig)
        plt.close(fig)


if __name__ == "__main__":
    unittest.main()