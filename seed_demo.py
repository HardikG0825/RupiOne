"""Load demo data into RupiOne: 49 expenses over 2 months and 6 shared roommate expenses.

Run:  python seed_demo.py
Safe to run many times: the UNIQUE rules in db.py skip duplicates.
"""

from db import add_expense, add_shared, init_db

# Change these two months if you want the demo to look current.
MONTH_1 = "2025-01"
MONTH_2 = "2025-02"

# (day, amount_month_1, amount_month_2, category, description)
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

# (date, description, amount, paid_by) - four roommates
SHARED = [
    ("2025-01-02", "Monthly rent split", 24000, "Hardik"),
    ("2025-01-10", "Electricity bill", 3200, "Prityesh"),
    ("2025-01-15", "Groceries for the flat", 2800, "Pratham"),
    ("2025-01-20", "Wifi and cable", 1500, "Hari"),
    ("2025-02-05", "Gas cylinder", 1100, "Hardik"),
    ("2025-02-14", "Dinner outing", 3600, "Prityesh"),
]


def seed():
    """Insert demo expenses and shared rows. Returns (added_expenses, added_shared)."""
    init_db()
    added_expenses = 0
    for day, amt1, amt2, category, description in TEMPLATE:
        for month, amount in ((MONTH_1, amt1), (MONTH_2, amt2)):
            if amount <= 0:
                continue
            date = f"{month}-{day:02d}"
            if add_expense(date, amount, category, description, source="manual"):
                added_expenses += 1

    added_shared = 0
    for date, description, amount, paid_by in SHARED:
        if add_shared(date, description, amount, paid_by):
            added_shared += 1
    return added_expenses, added_shared


if __name__ == "__main__":
    exp, sh = seed()
    print(f"Added {exp} expenses and {sh} shared expenses.")
    if exp == 0 and sh == 0:
        print("Demo data was already loaded (duplicates skipped).")