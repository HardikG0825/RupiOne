"""RupiOne database layer: SQLite storage, validation, CRUD, shared expenses, CSV export."""

import sqlite3
from datetime import datetime

import pandas as pd

DB_FILE = "expenses.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,                       -- YYYY-MM-DD
    amount REAL NOT NULL CHECK(amount > 0),
    category TEXT NOT NULL,
    description TEXT DEFAULT '',
    source TEXT DEFAULT 'manual',             -- manual or import
    UNIQUE(date, amount, description)
);
CREATE TABLE IF NOT EXISTS shared (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    description TEXT DEFAULT '',
    amount REAL NOT NULL CHECK(amount > 0),
    paid_by TEXT NOT NULL,
    UNIQUE(date, description, amount, paid_by)
);
"""

EXPENSE_COLUMNS = ["id", "date", "amount", "category", "description", "source"]
SHARED_COLUMNS = ["id", "date", "description", "amount", "paid_by"]
ALLOWED_FIELDS = {"date", "amount", "category", "description"}


# --------------------------------------------------------------------------
# Connection and setup
# --------------------------------------------------------------------------
def get_connection():
    """Open a connection to the SQLite database file."""
    return sqlite3.connect(DB_FILE)


def init_db():
    """Create the expenses and shared tables if they are missing."""
    conn = get_connection()
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()


# --------------------------------------------------------------------------
# Validation
# --------------------------------------------------------------------------
def _check_date(date_str):
    """Raise ValueError unless date_str is a real date in YYYY-MM-DD format."""
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
    except (TypeError, ValueError):
        raise ValueError("Date must be in YYYY-MM-DD format")


def _check_amount(amount):
    """Return amount as a float, or raise ValueError if not a positive number."""
    try:
        amount = float(amount)
    except (TypeError, ValueError):
        raise ValueError("Amount must be a number")
    if amount != amount or amount in (float("inf"), float("-inf")):
        raise ValueError("Amount must be a real number")
    if amount <= 0:
        raise ValueError("Amount must be greater than zero")
    return amount


def validate_expense(amount, category, date_str):
    """Validate expense input. Raise ValueError with a clear message if invalid.

    Returns the amount as a float when everything is valid.
    """
    amount = _check_amount(amount)
    if not str(category).strip():
        raise ValueError("Category cannot be empty")
    _check_date(date_str)
    return amount


# --------------------------------------------------------------------------
# Expenses
# --------------------------------------------------------------------------
def add_expense(date, amount, category, description="", source="manual"):
    """Validate and insert an expense.

    Returns the new id, or None if the same date + amount + description
    already exists (duplicate).
    """
    amount = validate_expense(amount, category, date)
    description = (description or "").strip()
    conn = get_connection()
    try:
        cur = conn.execute(
            "INSERT INTO expenses (date, amount, category, description, source) "
            "VALUES (?, ?, ?, ?, ?)",
            (date, amount, str(category).strip(), description, source),
        )
        conn.commit()
        return cur.lastrowid
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()


def get_expenses(month=None):
    """Return expenses as a pandas DataFrame, newest first.

    month: optional 'YYYY-MM' filter. The DataFrame always has the columns
    id, date, amount, category, description, source, even when empty.
    """
    query = "SELECT id, date, amount, category, description, source FROM expenses"
    params = ()
    if month:
        try:
            datetime.strptime(month, "%Y-%m")
        except (TypeError, ValueError):
            raise ValueError("Month must be in YYYY-MM format")
        query += " WHERE date LIKE ?"
        params = (month + "%",)
    query += " ORDER BY date DESC, id DESC"
    conn = get_connection()
    try:
        df = pd.read_sql_query(query, conn, params=params)
    finally:
        conn.close()
    return df.reindex(columns=EXPENSE_COLUMNS)


def update_expense(id, **fields):
    """Update allowed fields (date, amount, category, description) of one expense.

    Re-validates the final values. Returns True if a row changed, else False.
    """
    fields = {k: v for k, v in fields.items() if k in ALLOWED_FIELDS}
    if not fields:
        return False

    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT date, amount, category, description FROM expenses WHERE id = ?",
            (id,),
        ).fetchone()
        if row is None:
            return False
        merged = dict(zip(["date", "amount", "category", "description"], row))
        merged.update(fields)

        merged["amount"] = validate_expense(
            merged["amount"], merged["category"], merged["date"]
        )
        merged["category"] = str(merged["category"]).strip()
        merged["description"] = (merged["description"] or "").strip()

        # Column names come only from the ALLOWED_FIELDS whitelist; values use ?.
        sets = ", ".join(f"{k} = ?" for k in fields)
        values = [merged[k] for k in fields]
        try:
            cur = conn.execute(
                f"UPDATE expenses SET {sets} WHERE id = ?", (*values, id)
            )
            conn.commit()
        except sqlite3.IntegrityError:
            return False  # would create a duplicate
        return cur.rowcount > 0
    finally:
        conn.close()


def delete_expense(id):
    """Delete one expense. Returns True if a row was removed, else False."""
    conn = get_connection()
    try:
        cur = conn.execute("DELETE FROM expenses WHERE id = ?", (id,))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


# --------------------------------------------------------------------------
# Shared expenses
# --------------------------------------------------------------------------
def add_shared(date, description, amount, paid_by):
    """Validate and insert a shared expense. Returns the new id, or None if duplicate."""
    amount = _check_amount(amount)
    _check_date(date)
    paid_by = str(paid_by or "").strip()
    if not paid_by:
        raise ValueError("Paid by cannot be empty")
    description = (description or "").strip()
    conn = get_connection()
    try:
        cur = conn.execute(
            "INSERT INTO shared (date, description, amount, paid_by) "
            "VALUES (?, ?, ?, ?)",
            (date, description, amount, paid_by),
        )
        conn.commit()
        return cur.lastrowid
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()


def get_shared():
    """Return all shared expenses as a DataFrame (columns id, date, description, amount, paid_by)."""
    conn = get_connection()
    try:
        df = pd.read_sql_query(
            "SELECT id, date, description, amount, paid_by FROM shared "
            "ORDER BY date DESC, id DESC",
            conn,
        )
    finally:
        conn.close()
    return df.reindex(columns=SHARED_COLUMNS)


# --------------------------------------------------------------------------
# Export
# --------------------------------------------------------------------------
def export_csv(df):
    """Return the DataFrame as CSV text (for st.download_button)."""
    return df.to_csv(index=False)


# --------------------------------------------------------------------------
# Self-test: python db.py   (uses a temporary file, your real data is safe)
# --------------------------------------------------------------------------
if __name__ == "__main__":
    import os

    DB_FILE = "test_expenses.db"
    if os.path.exists(DB_FILE):
        os.remove(DB_FILE)
    init_db()

    print("--- 3 good inputs ---")
    print("Good:", add_expense("2025-01-15", 250, "Food", "Lunch"))
    print("Good:", add_expense("2025-01-16", "99.5", "Transport", "Bus pass"))
    print("Good:", add_expense("2025-01-17", 1200, "Bills", "Mom's phone bill"))

    print("--- 4 bad inputs ---")
    bad = [
        (-5, "Food", "2025-01-15"),
        (0, "Food", "2025-01-15"),
        (100, "  ", "2025-01-15"),
        (100, "Food", "15-01-2025"),
    ]
    for a, c, d in bad:
        try:
            add_expense(d, a, c)
            print("PROBLEM: accepted", a, repr(c), d)
        except ValueError as e:
            print("Rejected OK:", e)

    print("--- duplicate (expect None) ---")
    print("Duplicate:", add_expense("2025-01-15", 250, "Food", "Lunch"))

    print("--- month filter ---")
    print(len(get_expenses("2025-01")), "rows in 2025-01,",
          len(get_expenses("2025-02")), "rows in 2025-02")

    print("--- update / delete ---")
    print("Update:", update_expense(1, amount=300))
    print("Update bad:", end=" ")
    try:
        update_expense(1, amount=-1)
    except ValueError as e:
        print("Rejected OK:", e)
    print("Delete:", delete_expense(2), "| Delete missing:", delete_expense(999))

    print("--- shared ---")
    print("Shared:", add_shared("2025-01-20", "Groceries", 800, "Hardik"))
    print("Shared duplicate:", add_shared("2025-01-20", "Groceries", 800, "Hardik"))
    print(get_shared())

    print("--- export ---")
    print(export_csv(get_expenses()))

    os.remove(DB_FILE)