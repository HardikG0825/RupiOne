"""Load demo data into RupiOne: expenses over 2 months and 6 shared expenses.

Run:  python seed_demo.py
Safe to run many times once Phase 3 per-user UNIQUE constraints are in place.
"""

from datetime import date, timedelta

from db import add_expense, add_shared, init_db

# (day, amount_prev_month, amount_curr_month, category, description)
TEMPLATE = [
    (1, 12000, 12000, "Rent", "Monthly room rent"),
    (2, 450, 520, "Food", "Swiggy dinner"),
    (3, 180, 150, "Transport", "Uber to office"),
    (4, 899, 899, "Entertainment", "Netflix subscription"),
    (5, 1250, 1380, "Groceries", "BigBasket order"),
    (6, 320, 280, "Food", "Zomato lunch"),
    (7, 2100, 1850, "Shopping", "Amazon order - headphones"),
    (8, 90, 110, "Transport", "Metro card recharge"),
    (9, 650, 700, "Food", "Cafe with friends"),
    (10, 1600, 1750, "Bills", "Electricity bill"),
    (11, 499, 499, "Bills", "Mobile recharge"),
    (12, 750, 600, "Health", "Pharmacy - medicines"),
    (13, 380, 420, "Food", "Biryani takeaway"),
    (14, 1100, 950, "Entertainment", "Movie night tickets"),
    (15, 210, 240, "Transport", "Petrol"),
    (16, 1450, 1520, "Groceries", "Dmart monthly stock"),
    (17, 560, 480, "Food", "Pizza order"),
    (18, 3200, 0, "Shopping", "Myntra - jacket"),
    (19, 150, 170, "Transport", "Auto rickshaw"),
    (20, 999, 999, "Bills", "Internet broadband"),
    (21, 420, 390, "Food", "Weekend brunch"),
    (22, 1800, 2200, "Education", "Online course fee"),
    (23, 275, 300, "Health", "Gym day pass"),
    (24, 340, 360, "Food", "Chai and snacks"),
    (25, 800, 1500, "Entertainment", "Concert / outing"),
]


def _demo_months(today=None):
    """Return (prev_month_last_day, curr_today) for dynamic demo dates."""
    today = today or date.today()
    prev_last = today.replace(day=1) - timedelta(days=1)
    return prev_last, today


def seed(user=None):
    """Insert demo expenses and shared rows. Returns (added_expenses, added_shared)."""
    init_db()
    prev_last, today = _demo_months()
    prev_prefix = prev_last.strftime("%Y-%m")
    curr_prefix = today.strftime("%Y-%m")

    added_expenses = 0
    for day, amt_prev, amt_curr, category, description in TEMPLATE:
        if amt_prev > 0 and day <= prev_last.day:
            if add_expense(
                f"{prev_prefix}-{day:02d}",
                amt_prev,
                category,
                description,
                source="manual",
                user=user,
            ):
                added_expenses += 1

        if amt_curr > 0 and day <= today.day:
            if add_expense(
                f"{curr_prefix}-{day:02d}",
                amt_curr,
                category,
                description,
                source="manual",
                user=user,
            ):
                added_expenses += 1

    shared_rows = [
        (f"{prev_prefix}-02", "Monthly rent split", 24000, "Hardik"),
        (f"{prev_prefix}-10", "Electricity bill", 3200, "Prityesh"),
        (f"{prev_prefix}-15", "Groceries for the flat", 2800, "Pratham"),
        (f"{prev_prefix}-20", "Wifi and cable", 1500, "Hari"),
        (f"{curr_prefix}-{min(5, today.day):02d}", "Gas cylinder", 1100, "Hardik"),
        (f"{curr_prefix}-{min(14, today.day):02d}", "Dinner outing", 3600, "Prityesh"),
    ]

    added_shared = 0
    for d_str, description, amount, paid_by in shared_rows:
        if add_shared(d_str, description, amount, paid_by, user=user):
            added_shared += 1

    return added_expenses, added_shared


if __name__ == "__main__":
    exp, sh = seed()
    print(f"Added {exp} expenses and {sh} shared expenses.")
    if exp == 0 and sh == 0:
        print("Demo data was already loaded (duplicates skipped).")