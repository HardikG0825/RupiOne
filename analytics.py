"""RupiOne analytics: monthly summary, month-end projection, budget report, charts."""

import calendar
from datetime import date

import pandas as pd
from matplotlib.figure import Figure

CATEGORY_COLORS = {
    "Food": "#FF7A59", "Groceries": "#34C38F", "Transport": "#4DA3FF",
    "Bills": "#F7B84B", "Rent": "#8B7CFF", "Shopping": "#FF5CA8",
    "Entertainment": "#B07CFF", "Health": "#2EC4B6", "Education": "#5B8DEF",
    "Other": "#9AA0B4",
}
_FALLBACK_COLORS = ["#7C5CFF", "#00C2A8", "#FF7A59", "#F7B84B", "#4DA3FF"]
_TEXT = "#7B8196"        # readable on both light and dark pages
_ACCENT = "#8B7CFF"


def color_for(category, index=0):
    """Return the chart colour of a category."""
    return CATEGORY_COLORS.get(category, _FALLBACK_COLORS[index % len(_FALLBACK_COLORS)])


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def _resolve_day(year, month, as_of_day=None):
    """Return (day, days_in_month). Uses today for the current month, else the full month."""
    days_in_month = calendar.monthrange(year, month)[1]
    if as_of_day:
        return min(max(int(as_of_day), 1), days_in_month), days_in_month
    today = date.today()
    if (today.year, today.month) == (year, month):
        return today.day, days_in_month
    return days_in_month, days_in_month


def _month_slice(df, year, month, up_to_day=None):
    """Return only the rows of one month (optionally up to a day of the month)."""
    if df is None or df.empty:
        return pd.DataFrame(columns=["id", "date", "amount", "category",
                                     "description", "source"])
    rows = df[df["date"].str.startswith(f"{year:04d}-{month:02d}")]
    if up_to_day:
        rows = rows[rows["date"].str[8:10].astype(int) <= up_to_day]
    return rows


def _new_figure(width, height):
    """Create a transparent figure so charts blend into light and dark themes."""
    fig = Figure(figsize=(width, height))
    fig.patch.set_alpha(0)
    ax = fig.subplots()
    ax.set_facecolor("none")
    return fig, ax


def _clean_axes(ax):
    """Remove clutter: no frame, soft ticks."""
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)
    ax.tick_params(colors=_TEXT, length=0)


# --------------------------------------------------------------------------
# Numbers
# --------------------------------------------------------------------------
def monthly_summary(df):
    """Return a DataFrame with columns category and total, highest total first."""
    if df is None or df.empty:
        return pd.DataFrame(columns=["category", "total"])
    summary = (df.groupby("category", as_index=False)["amount"].sum()
                 .rename(columns={"amount": "total"}))
    return summary.sort_values("total", ascending=False).reset_index(drop=True)


def monthly_trend(df, months=6):
    """Return a DataFrame with columns month (YYYY-MM) and total for the latest months."""
    if df is None or df.empty:
        return pd.DataFrame(columns=["month", "total"])
    trend = (df.assign(month=df["date"].str[:7]).groupby("month", as_index=False)
               ["amount"].sum().rename(columns={"amount": "total"}))
    return trend.sort_values("month").tail(months).reset_index(drop=True)


def project_month_end(spent, day, days_in_month):
    """Project total month spending from the spend so far (straight-line pace)."""
    if day <= 0:
        return float(spent)
    day = min(day, days_in_month)
    return round(spent / day * days_in_month, 2)


def month_report(df, year, month, budget, as_of_day=None, limits=None):
    """Build a budget report for one month.

    Returns a dict: spent, projected, overspend, status, summary,
    category_alerts, plus day, days_in_month and budget.
    limits is an optional dict {category: limit}.
    """
    day, days_in_month = _resolve_day(year, month, as_of_day)
    rows = _month_slice(df, year, month, day)
    spent = round(float(rows["amount"].sum()), 2) if not rows.empty else 0.0
    projected = project_month_end(spent, day, days_in_month)
    overspend = round(max(0.0, projected - budget), 2) if budget > 0 else 0.0

    if budget <= 0:
        status = "No budget set"
    elif spent > budget:
        status = "Over budget"
    elif projected > budget:
        status = "At risk"
    else:
        status = "On track"

    summary = monthly_summary(rows)
    alerts = []
    for category, limit in (limits or {}).items():
        total = summary.loc[summary["category"] == category, "total"].sum()
        if limit > 0 and total > limit:
            alerts.append(f"{category}: spent ₹{total:,.0f}, limit is ₹{limit:,.0f}")

    return {
        "spent": spent,
        "projected": projected,
        "overspend": overspend,
        "status": status,
        "summary": summary,
        "category_alerts": alerts,
        "day": day,
        "days_in_month": days_in_month,
        "budget": budget,
    }


# --------------------------------------------------------------------------
# Charts (matplotlib Figure objects, or None when there is no data)
# --------------------------------------------------------------------------
def pie_chart(summary):
    """Donut chart of spending by category, with the total in the middle."""
    if summary is None or summary.empty:
        return None
    fig, ax = _new_figure(5.2, 4)
    colors = [color_for(c, i) for i, c in enumerate(summary["category"])]
    wedges, _ = ax.pie(summary["total"], colors=colors, startangle=90,
                       counterclock=False,
                       wedgeprops={"width": 0.38, "edgecolor": "none"})
    ax.text(0, 0.07, f"₹{summary['total'].sum():,.0f}", ha="center", va="center",
            fontsize=17, fontweight="bold", color=_TEXT)
    ax.text(0, -0.17, "total spent", ha="center", va="center", fontsize=9,
            color=_TEXT)
    ax.legend(wedges, [f"{c}   ₹{t:,.0f}" for c, t in
                       zip(summary["category"], summary["total"])],
              loc="center left", bbox_to_anchor=(1.0, 0.5), frameon=False,
              labelcolor=_TEXT, fontsize=9)
    ax.set_aspect("equal")
    return fig


def bar_chart(summary):
    """Horizontal bar chart of spending by category."""
    if summary is None or summary.empty:
        return None
    fig, ax = _new_figure(5.2, 4)
    ordered = summary.sort_values("total")
    colors = [color_for(c, i) for i, c in enumerate(ordered["category"])]
    bars = ax.barh(ordered["category"], ordered["total"], color=colors, height=0.62)
    top = float(ordered["total"].max())
    for bar, value in zip(bars, ordered["total"]):
        ax.text(bar.get_width() + top * 0.02, bar.get_y() + bar.get_height() / 2,
                f"₹{value:,.0f}", va="center", fontsize=9, color=_TEXT)
    ax.set_xlim(0, top * 1.28)
    ax.xaxis.set_visible(False)
    _clean_axes(ax)
    return fig


def projection_chart(df, year, month, budget, as_of_day=None):
    """Area chart: cumulative spending, projected month end, and the budget line."""
    day, days_in_month = _resolve_day(year, month, as_of_day)
    rows = _month_slice(df, year, month, day)
    if rows.empty:
        return None

    daily = rows.assign(day=rows["date"].str[8:10].astype(int)).groupby("day")["amount"].sum()
    cumulative = daily.reindex(range(1, day + 1), fill_value=0).cumsum()
    spent = float(cumulative.iloc[-1])
    projected = project_month_end(spent, day, days_in_month)

    fig, ax = _new_figure(9, 3.6)
    ax.fill_between(cumulative.index, cumulative.values, color=_ACCENT, alpha=0.18)
    ax.plot(cumulative.index, cumulative.values, color=_ACCENT, linewidth=2.4,
            marker="o", markersize=4, label="Spent so far")
    if day < days_in_month:
        ax.plot([day, days_in_month], [spent, projected], linestyle="--",
                color="#00C2A8", linewidth=2, label=f"Projected ₹{projected:,.0f}")
    if budget > 0:
        ax.axhline(budget, color="#FF5C7A", linestyle=":", linewidth=2,
                   label=f"Budget ₹{budget:,.0f}")
    ax.set_xlim(1, days_in_month)
    ax.set_ylim(bottom=0)
    ax.set_xlabel("Day of month", color=_TEXT, fontsize=9)
    ax.grid(axis="y", color=_TEXT, alpha=0.18)
    _clean_axes(ax)
    ax.legend(frameon=False, labelcolor=_TEXT, fontsize=9, loc="upper left")
    fig.tight_layout()
    return fig
