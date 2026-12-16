"""Analytics and charts for the Smart Expense Tracker.

Owner: Pratham
Functions here take a pandas DataFrame (from db.get_expenses()) and return
numbers, dicts, tables or matplotlib Figures. No database code lives here.

Expected DataFrame columns: id, date (text 'YYYY-MM-DD'), amount, category,
description, source.
"""

import calendar
from datetime import date

import matplotlib

matplotlib.use("Agg")  # safe for servers (no pop-up windows)
import matplotlib.pyplot as plt
import pandas as pd


# ---------------------------------------------------------------- Day 1 ----
def days_in_month(year, month):
    """Return how many days the given month has (handles leap years)."""
    return calendar.monthrange(year, month)[1]


def project_month_end(spent, day, days_in_month):
    """Predict month-end spending: spent so far / day of month x days in month."""
    if day <= 0:
        raise ValueError("Day of month must be 1 or more")
    return spent / day * days_in_month


def budget_status(projected, budget):
    """Compare the projected spend with the budget."""
    overspend = projected - budget
    return {
        "projected": round(projected, 2),
        "overspend": round(max(overspend, 0), 2),
        "status": "OVERSPEND" if overspend > 0 else "OK",
    }


def monthly_summary(df):
    """Total spend per category as a DataFrame (category, total), highest first."""
    if df is None or df.empty:
        return pd.DataFrame(columns=["category", "total"])
    out = df.groupby("category")["amount"].sum().reset_index()
    out.columns = ["category", "total"]
    return out.sort_values("total", ascending=False).reset_index(drop=True)


# ---------------------------------------------------------------- Day 2 ----
def _filter_month(df, year, month):
    """Return only the rows of df that belong to the given year and month."""
    if df is None or df.empty:
        return pd.DataFrame(columns=["date", "amount", "category"])
    prefix = "%04d-%02d" % (year, month)
    return df[df["date"].astype(str).str.startswith(prefix)]


def month_report(df, year, month, budget, as_of_day=None, limits=None):
    """Build one report dict for a month.

    Keys: spent, projected, overspend, status, summary, category_alerts.
    limits is an optional dict such as {'Food': 3000}.
    """
    dim = days_in_month(year, month)
    m = _filter_month(df, year, month)

    today = date.today()
    if as_of_day:
        day = as_of_day
    elif (today.year, today.month) == (year, month):
        day = today.day  # current month: only part of it has happened
    else:
        day = dim  # past month: the whole month already happened

    # Only count expenses up to the as-of day, so spent matches the day used
    if not m.empty:
        m = m[m["date"].astype(str).str[8:10].astype(int) <= day]
    spent = float(m["amount"].sum()) if not m.empty else 0.0

    projected = project_month_end(spent, day, dim) if spent else 0.0
    report = budget_status(projected, budget)
    report.update({"spent": round(spent, 2), "summary": monthly_summary(m)})

    report["category_alerts"] = []
    for cat, lim in (limits or {}).items():
        cat_total = m[m["category"] == cat]["amount"].sum() if not m.empty else 0
        if cat_total > lim:
            report["category_alerts"].append(
                "%s: Rs %.0f spent, limit Rs %.0f" % (cat, cat_total, lim)
            )
    return report


# ---------------------------------------------------------------- Day 3 ----
def pie_chart(summary):
    """Pie chart of category share. Returns a Figure, or None if no data."""
    if summary is None or summary.empty:
        return None
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    wedges, _texts, _autotexts = ax.pie(
        summary["total"],
        autopct=lambda p: "%1.0f%%" % p if p >= 4 else "",  # hide tiny labels
        pctdistance=0.78,
        startangle=90,
    )
    ax.legend(wedges, summary["category"], title="Category",
              loc="center left", bbox_to_anchor=(1, 0.5))
    ax.set_title("Spending by category")
    fig.subplots_adjust(left=0.02, right=0.70)  # leave room for the legend
    return fig


def bar_chart(summary):
    """Bar chart of total per category. Returns a Figure, or None if no data."""
    if summary is None or summary.empty:
        return None
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(summary["category"], summary["total"])
    ax.set_xlabel("Category")
    ax.set_ylabel("Total spent (Rs)")
    ax.set_title("Spending by category")
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
    fig.tight_layout()
    return fig


def projection_chart(df, year, month, budget):
    """Cumulative daily spend (line) against the budget (dashed line).

    Returns a Figure, or None if the month has no data.
    """
    m = _filter_month(df, year, month)
    if m.empty:
        return None
    m = m.copy()
    m["day"] = m["date"].astype(str).str[8:10].astype(int)
    daily = m.groupby("day")["amount"].sum()

    dim = days_in_month(year, month)
    today = date.today()
    last_day = today.day if (today.year, today.month) == (year, month) else dim
    days = list(range(1, last_day + 1))
    cumulative = daily.reindex(days, fill_value=0).cumsum()

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(days, cumulative.values, marker="o", markersize=3,
            label="Cumulative spend")
    ax.axhline(budget, linestyle="--", color="red", label="Budget")
    ax.set_xlim(1, dim)
    ax.set_xlabel("Day of month")
    ax.set_ylabel("Rs")
    ax.set_title("Spending vs budget")
    ax.legend()
    fig.tight_layout()
    return fig