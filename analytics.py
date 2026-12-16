
"""
Analytics and Charts for Smart Expense Tracker

Owner: Pratham

This file contains:
Day 1: Basic analytics
Day 2: Monthly reports
Day 3: Charts

Expected DataFrame columns:
id, date, amount, category, description, source
"""

import calendar
from datetime import date

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd


# ============================================================
# DAY 1 - BASIC ANALYTICS
# ============================================================

def days_in_month(year, month):
    """Return the number of days in a month."""
    if not 1 <= month <= 12:
        raise ValueError("Month must be between 1 and 12")

    return calendar.monthrange(year, month)[1]


def project_month_end(spent, day, days_in_month):
    """Predict total spending at the end of the month."""

    if day <= 0:
        raise ValueError("Day must be greater than 0")

    if days_in_month <= 0 or day > days_in_month:
        raise ValueError("Invalid number of days")

    return round((spent / day) * days_in_month, 2)


def budget_status(projected, budget):
    """Check whether projected spending exceeds the budget."""

    overspend = projected - budget

    return {
        "projected": round(projected, 2),
        "overspend": round(max(overspend, 0), 2),
        "status": "OVERSPEND" if overspend > 0 else "OK"
    }


def monthly_summary(df):
    """Calculate total spending for each category."""

    if df is None or df.empty:
        return pd.DataFrame(columns=["category", "total"])

    summary = (
        df.groupby("category")["amount"]
        .sum()
        .reset_index(name="total")
        .sort_values("total", ascending=False)
        .reset_index(drop=True)
    )

    return summary


# ============================================================
# DAY 2 - MONTHLY REPORTS
# ============================================================

def _filter_month(df, year, month):
    """Filter expenses belonging to a particular month."""

    if df is None or df.empty:
        return pd.DataFrame(
            columns=["date", "amount", "category"]
        )

    dates = pd.to_datetime(df["date"], errors="coerce")

    mask = (
        (dates.dt.year == year) &
        (dates.dt.month == month)
    )

    return df.loc[mask].copy()


def month_report(df, year, month, budget,
                 as_of_day=None, limits=None):
    """Generate a monthly spending report."""

    dim = days_in_month(year, month)

    today = date.today()

    if as_of_day is not None:
        day = as_of_day
    elif (today.year, today.month) == (year, month):
        day = today.day
    else:
        day = dim

    if not 1 <= day <= dim:
        raise ValueError("Invalid day for the selected month")

    m = _filter_month(df, year, month)

    if not m.empty:
        dates = pd.to_datetime(m["date"], errors="coerce")

        m = m.loc[dates.dt.day <= day].copy()

    spent = float(m["amount"].sum()) if not m.empty else 0.0

    if spent:
        projected = project_month_end(spent, day, dim)
    else:
        projected = 0.0

    report = budget_status(projected, budget)

    report["spent"] = round(spent, 2)
    report["summary"] = monthly_summary(m)

    report["category_alerts"] = []

    for category, limit in (limits or {}).items():

        if not m.empty:
            cat_total = m.loc[
                m["category"] == category, "amount"
            ].sum()
        else:
            cat_total = 0

        if cat_total > limit:
            report["category_alerts"].append(
                f"{category}: Rs {cat_total:.0f} spent, "
                f"limit Rs {limit:.0f}"
            )

    return report


# ============================================================
# DAY 3 - CHARTS
# ============================================================

def pie_chart(summary):
    """Create a pie chart of category spending."""

    if summary is None or summary.empty:
        return None

    fig, ax = plt.subplots(figsize=(6.5, 4.5))

    wedges, _texts, _autotexts = ax.pie(
        summary["total"],
        autopct=lambda p: f"{p:.0f}%" if p >= 4 else "",
        pctdistance=0.78,
        startangle=90
    )

    ax.legend(
        wedges,
        summary["category"],
        title="Category",
        loc="center left",
        bbox_to_anchor=(1, 0.5)
    )

    ax.set_title("Spending by Category")

    fig.subplots_adjust(left=0.02, right=0.70)

    return fig


def bar_chart(summary):
    """Create a bar chart of category spending."""

    if summary is None or summary.empty:
        return None

    fig, ax = plt.subplots(figsize=(6, 4))

    ax.bar(
        summary["category"],
        summary["total"]
    )

    ax.set_xlabel("Category")
    ax.set_ylabel("Total Spent (Rs)")
    ax.set_title("Spending by Category")

    plt.setp(
        ax.get_xticklabels(),
        rotation=30,
        ha="right"
    )

    fig.tight_layout()

    return fig


def projection_chart(df, year, month, budget):
    """Create cumulative spending versus budget chart."""

    m = _filter_month(df, year, month)

    if m.empty:
        return None

    m["day"] = pd.to_datetime(
        m["date"], errors="coerce"
    ).dt.day

    m = m.dropna(subset=["day"])

    daily = m.groupby("day")["amount"].sum()

    dim = days_in_month(year, month)

    today = date.today()

    if (today.year, today.month) == (year, month):
        last_day = today.day
    else:
        last_day = dim

    days = list(range(1, last_day + 1))

    cumulative = daily.reindex(
        days, fill_value=0
    ).cumsum()

    fig, ax = plt.subplots(figsize=(6, 4))

    ax.plot(
        days,
        cumulative.values,
        marker="o",
        markersize=3,
        label="Cumulative Spending"
    )

    ax.axhline(
        budget,
        linestyle="--",
        color="red",
        label="Budget"
    )

    ax.set_xlim(1, dim)
    ax.set_xlabel("Day of Month")
    ax.set_ylabel("Amount (Rs)")
    ax.set_title("Spending vs Budget")

    ax.legend()
    fig.tight_layout()

    return fig


# ============================================================
# TESTING - RUN THIS FILE DIRECTLY
# ============================================================

if __name__ == "__main__":

    print("\n====================================")
    print(" SMART EXPENSE TRACKER - PRATHAM")
    print("====================================")

    # Sample expense data for testing
    data = {
        "id": [1, 2, 3, 4, 5],
        "date": [
            "2026-12-01",
            "2026-12-03",
            "2026-12-05",
            "2026-12-07",
            "2026-12-10"
        ],
        "amount": [500, 1000, 300, 700, 500],
        "category": [
            "Food",
            "Shopping",
            "Food",
            "Travel",
            "Food"
        ],
        "description": [
            "Lunch",
            "Clothes",
            "Snacks",
            "Bus",
            "Dinner"
        ],
        "source": [
            "Cash",
            "UPI",
            "Cash",
            "UPI",
            "Cash"
        ]
    }

    df = pd.DataFrame(data)

    # DAY 1 TESTS
    print("\n========== DAY 1 ==========")

    print("\n1. Days in Month")

    print("January 2026:", days_in_month(2026, 1))
    print("February 2024:", days_in_month(2024, 2))

    print("\n2. Monthly Projection")

    result = project_month_end(3000, 10, 30)

    print("Predicted Spending: Rs.", result)

    print("\n3. Budget Status")

    print(budget_status(9000, 8000))

    print("\n4. Monthly Summary")

    summary = monthly_summary(df)

    print(summary.to_string(index=False))

    # DAY 2 TESTS
    print("\n========== DAY 2 ==========")

    report = month_report(
        df,
        2026,
        12,
        budget=5000,
        as_of_day=15,
        limits={"Food": 1000}
    )

    print("\nMonthly Report:")

    print("Total Spent:", report["spent"])
    print("Projected:", report["projected"])
    print("Overspend:", report["overspend"])
    print("Status:", report["status"])

    print("\nCategory Summary:")

    print(report["summary"].to_string(index=False))

    print("\nCategory Alerts:")

    print(report["category_alerts"])

    # DAY 3 TESTS
    print("\n========== DAY 3 ==========")

    pie = pie_chart(summary)

    if pie is not None:
        pie.savefig("pie_chart.png")
        plt.close(pie)
        print("Pie chart saved: pie_chart.png")

    bar = bar_chart(summary)

    if bar is not None:
        bar.savefig("bar_chart.png")
        plt.close(bar)
        print("Bar chart saved: bar_chart.png")

    projection = projection_chart(
        df, 2026, 12, 5000
    )

    if projection is not None:
        projection.savefig("projection_chart.png")
        plt.close(projection)
        print("Projection chart saved: projection_chart.png")

    print("\n====================================")
    print(" ALL TESTS COMPLETED SUCCESSFULLY")
    print("====================================")
