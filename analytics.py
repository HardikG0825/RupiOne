"""Analytics and Charts for Smart Expense Tracker.

Owner: Pratham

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
    if spent < 0:
        raise ValueError("Spent amount cannot be negative")
    if day <= 0:
        raise ValueError("Day must be greater than 0")
    if days_in_month <= 0 or day > days_in_month:
        raise ValueError("Invalid number of days")
    return round((spent / day) * days_in_month, 2)


def budget_status(projected, budget):
    """Check whether projected spending exceeds the budget."""
    if budget < 0:
        raise ValueError("Budget cannot be negative")
    overspend = projected - budget
    return {
        "projected": round(projected, 2),
        "overspend": round(max(overspend, 0), 2),
        "status": "OVERSPEND" if overspend > 0 else "OK",
    }


def monthly_summary(df):
    """Calculate total spending for each category, sorted highest first."""
    if df is None or df.empty:
        return pd.DataFrame(columns=["category", "total"])
    if "category" not in df.columns or "amount" not in df.columns:
        raise ValueError("DataFrame must contain 'category' and 'amount' columns")

    summary = (
        df.groupby("category")["amount"]
        .sum()
        .reset_index(name="total")
        .sort_values("total", ascending=False)
        .reset_index(drop=True)
    )
    return summary


def monthly_trend(df):
    """Calculate total spending per month (YYYY-MM), sorted chronologically."""
    if df is None or df.empty:
        return pd.DataFrame(columns=["month", "total"])
    if "date" not in df.columns or "amount" not in df.columns:
        raise ValueError("DataFrame must contain 'date' and 'amount' columns")

    dates = pd.to_datetime(df["date"], errors="coerce")
    valid = df.loc[dates.notna()].copy()
    if valid.empty:
        return pd.DataFrame(columns=["month", "total"])

    valid["month"] = dates.loc[dates.notna()].dt.strftime("%Y-%m")
    trend = (
        valid.groupby("month")["amount"]
        .sum()
        .reset_index(name="total")
        .sort_values("month")
        .reset_index(drop=True)
    )
    return trend


# ============================================================
# DAY 2 - MONTHLY REPORTS
# ============================================================

def _filter_month(df, year, month):
    """Filter expenses belonging to a particular month."""
    if df is None or df.empty:
        return pd.DataFrame(columns=["date", "amount", "category"])

    dates = pd.to_datetime(df["date"], errors="coerce")
    mask = (dates.dt.year == year) & (dates.dt.month == month)
    return df.loc[mask].copy()


def month_report(df, year, month, budget, as_of_day=None, limits=None):
    """Generate a monthly spending report."""
    if budget < 0:
        raise ValueError("Budget cannot be negative")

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
    projected = project_month_end(spent, day, dim) if spent else 0.0

    report = budget_status(projected, budget)
    report["spent"] = round(spent, 2)
    report["remaining"] = round(budget - spent, 2)
    report["day"] = day
    report["days_in_month"] = dim
    report["summary"] = monthly_summary(m)
    report["category_alerts"] = []

    for category, limit in (limits or {}).items():
        if limit <= 0:
            continue
        cat_total = (
            float(m.loc[m["category"] == category, "amount"].sum())
            if not m.empty
            else 0.0
        )
        if cat_total > limit:
            report["category_alerts"].append(
                f"{category}: Rs {cat_total:.0f} spent, limit Rs {limit:.0f}"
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
        startangle=90,
    )
    ax.legend(
        wedges,
        summary["category"],
        title="Category",
        loc="center left",
        bbox_to_anchor=(1, 0.5),
    )
    ax.set_title("Spending by Category")
    fig.subplots_adjust(left=0.02, right=0.70)
    return fig


def bar_chart(summary):
    """Create a bar chart of category spending."""
    if summary is None or summary.empty:
        return None

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(summary["category"], summary["total"], color="#2563EB")
    ax.set_xlabel("Category")
    ax.set_ylabel("Total Spent (Rs)")
    ax.set_title("Spending by Category")
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
    fig.tight_layout()
    return fig


def trend_chart(df):
    """Create a bar chart showing total spending per month."""
    trend = monthly_trend(df)
    if trend.empty:
        return None

    fig, ax = plt.subplots(figsize=(7, 3.6))
    ax.bar(trend["month"], trend["total"], color="#10B981", width=0.45)
    ax.set_xlabel("Month")
    ax.set_ylabel("Total Spent (Rs)")
    ax.set_title("Monthly Spending Trend")
    plt.setp(ax.get_xticklabels(), rotation=20, ha="right")
    fig.tight_layout()
    return fig


def projection_chart(df, year, month, budget):
    """Create cumulative spending versus budget chart."""
    m = _filter_month(df, year, month)
    if m.empty:
        return None

    m["day"] = pd.to_datetime(m["date"], errors="coerce").dt.day
    m = m.dropna(subset=["day"])
    if m.empty:
        return None

    daily = m.groupby("day")["amount"].sum()
    dim = days_in_month(year, month)
    today = date.today()
    last_day = today.day if (today.year, today.month) == (year, month) else dim

    days = list(range(1, last_day + 1))
    cumulative = daily.reindex(days, fill_value=0).cumsum()

    fig, ax = plt.subplots(figsize=(6.5, 4))
    ax.plot(
        days,
        cumulative.values,
        marker="o",
        markersize=3,
        color="#2563EB",
        label="Cumulative Spending",
    )
    ax.axhline(budget, linestyle="--", color="red", label="Budget")
    ax.set_xlim(1, dim)
    ax.set_xlabel("Day of Month")
    ax.set_ylabel("Amount (Rs)")
    ax.set_title("Spending vs Budget")
    ax.legend()
    fig.tight_layout()
    return fig


if __name__ == "__main__":
    sample = pd.DataFrame({
        "id": [1, 2, 3, 4, 5],
        "date": [
            "2026-12-01", "2026-12-03", "2026-12-05", "2026-12-07", "2026-12-10"
        ],
        "amount": [500, 1000, 300, 700, 500],
        "category": ["Food", "Shopping", "Food", "Transport", "Food"],
        "description": ["Lunch", "Clothes", "Snacks", "Bus", "Dinner"],
        "source": ["manual", "import", "manual", "import", "manual"],
    })
    print("Projection example:", project_month_end(3000, 10, 30))
    print("Budget status:", budget_status(9000, 8000))
    rep = month_report(sample, 2026, 12, budget=5000, as_of_day=15, limits={"Food": 1000})
    print("Report:", {k: v for k, v in rep.items() if k != "summary"})