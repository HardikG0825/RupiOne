"""RupiOne database layer: SQLite storage, accounts, expenses and shared expenses.

This version keeps the existing expenses.db file and adds account support.
"""

import hashlib
import hmac
import re
import sqlite3
from pathlib import Path
from datetime import datetime

import pandas as pd

DB_FILE = str(Path(__file__).resolve().with_name("expenses.db"))
EXPENSE_COLUMNS = ["id", "date", "amount", "category", "description", "source"]
SHARED_COLUMNS = ["id", "date", "description", "amount", "paid_by"]
ALLOWED_FIELDS = {"date", "amount", "category", "description"}


def configure(url=None):
    """This project version uses local SQLite; URL is accepted for compatibility."""
    global DB_FILE
    if url:
        raise ValueError("This db.py version is configured for local SQLite only; remove the online database URL.")


def storage_kind():
    return "sqlite"


def get_connection():
    conn = sqlite3.connect(DB_FILE, timeout=30)
    conn.row_factory = sqlite3.Row
    return conn


def _columns(conn, table):
    return {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}


def init_db():
    """Create tables and safely add account columns to an existing database."""
    conn = get_connection()
    try:
        conn.execute("""CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY COLLATE NOCASE,
            display_name TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            amount REAL NOT NULL CHECK(amount > 0),
            category TEXT NOT NULL,
            description TEXT DEFAULT '',
            source TEXT DEFAULT 'manual',
            user TEXT
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS shared (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            description TEXT DEFAULT '',
            amount REAL NOT NULL CHECK(amount > 0),
            paid_by TEXT NOT NULL,
            user TEXT
        )""")
        # Older databases may already have these tables without the account column.
        if "user" not in _columns(conn, "expenses"):
            conn.execute("ALTER TABLE expenses ADD COLUMN user TEXT")
        if "user" not in _columns(conn, "shared"):
            conn.execute("ALTER TABLE shared ADD COLUMN user TEXT")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_expenses_user_date ON expenses(user, date)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_shared_user_date ON shared(user, date)")
        conn.commit()
    finally:
        conn.close()


def _check_date(date_str):
    try:
        datetime.strptime(str(date_str), "%Y-%m-%d")
    except (TypeError, ValueError):
        raise ValueError("Date must be in YYYY-MM-DD format")


def _check_amount(amount):
    try:
        amount = float(amount)
    except (TypeError, ValueError):
        raise ValueError("Amount must be a number")
    if amount != amount or amount in (float("inf"), float("-inf")) or amount <= 0:
        raise ValueError("Amount must be greater than zero")
    return amount


def validate_expense(amount, category, date_str):
    amount = _check_amount(amount)
    if not str(category).strip():
        raise ValueError("Category cannot be empty")
    _check_date(date_str)
    return amount


def _password_hash(password, salt=None):
    salt = salt or __import__("secrets").token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 240000)
    return salt.hex() + "$" + digest.hex()


def _password_matches(password, stored):
    try:
        salt_hex, digest_hex = stored.split("$", 1)
        candidate = _password_hash(password, bytes.fromhex(salt_hex)).split("$", 1)[1]
        return hmac.compare_digest(candidate, digest_hex)
    except (ValueError, TypeError):
        return False


def create_user(username, password, display_name=""):
    username = str(username or "").strip()
    password = str(password or "")
    display_name = str(display_name or username).strip() or username
    if not re.fullmatch(r"[A-Za-z0-9._-]{3,30}", username):
        raise ValueError("Username must be 3-30 characters using letters, numbers, dot, dash or underscore.")
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters.")
    init_db()
    conn = get_connection()
    try:
        if conn.execute("SELECT 1 FROM users LIMIT 1").fetchone() is None:
            # Preserve old unassigned records by attaching them to the first account.
            conn.execute("UPDATE expenses SET user = ? WHERE user IS NULL", (username,))
            conn.execute("UPDATE shared SET user = ? WHERE user IS NULL", (username,))
        conn.execute("INSERT INTO users(username, display_name, password_hash) VALUES (?, ?, ?)",
                     (username, display_name, _password_hash(password)))
        conn.commit()
        return username
    except sqlite3.IntegrityError:
        raise ValueError("That username is already taken.")
    finally:
        conn.close()


def authenticate(username, password):
    init_db()
    conn = get_connection()
    try:
        row = conn.execute("SELECT username, display_name, password_hash FROM users WHERE username = ? COLLATE NOCASE",
                           (str(username or "").strip(),)).fetchone()
        if row is None or not _password_matches(str(password or ""), row["password_hash"]):
            return None
        return {"username": row["username"], "display_name": row["display_name"]}
    finally:
        conn.close()


def change_password(username, old_password, new_password):
    if len(str(new_password or "")) < 8:
        raise ValueError("New password must be at least 8 characters.")
    conn = get_connection()
    try:
        row = conn.execute("SELECT password_hash FROM users WHERE username = ? COLLATE NOCASE", (username,)).fetchone()
        if row is None or not _password_matches(str(old_password or ""), row["password_hash"]):
            raise ValueError("Current password is incorrect.")
        conn.execute("UPDATE users SET password_hash = ? WHERE username = ? COLLATE NOCASE",
                     (_password_hash(str(new_password)), username))
        conn.commit()
    finally:
        conn.close()


def add_expense(date, amount, category, description="", source="manual", user=None):
    amount = validate_expense(amount, category, date)
    description = (description or "").strip()
    conn = get_connection()
    try:
        cur = conn.execute("INSERT INTO expenses(date, amount, category, description, source, user) VALUES (?, ?, ?, ?, ?, ?)",
                           (date, amount, str(category).strip(), description, source, user))
        conn.commit()
        return cur.lastrowid
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()


def get_expenses(month=None, user=None):
    query = "SELECT id, date, amount, category, description, source FROM expenses"
    clauses, params = [], []
    if user is not None:
        clauses.append("user = ?")
        params.append(user)
    if month:
        try:
            datetime.strptime(month, "%Y-%m")
        except (TypeError, ValueError):
            raise ValueError("Month must be in YYYY-MM format")
        clauses.append("date LIKE ?")
        params.append(month + "%")
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    query += " ORDER BY date DESC, id DESC"
    conn = get_connection()
    try:
        df = pd.read_sql_query(query, conn, params=params)
    finally:
        conn.close()
    return df.reindex(columns=EXPENSE_COLUMNS)


def update_expense(id, user=None, **fields):
    fields = {k: v for k, v in fields.items() if k in ALLOWED_FIELDS}
    if not fields:
        return False
    conn = get_connection()
    try:
        sql = "SELECT date, amount, category, description FROM expenses WHERE id = ?"
        args = [id]
        if user is not None:
            sql += " AND user = ?"
            args.append(user)
        row = conn.execute(sql, args).fetchone()
        if row is None:
            return False
        merged = dict(zip(["date", "amount", "category", "description"], row))
        merged.update(fields)
        merged["amount"] = validate_expense(merged["amount"], merged["category"], merged["date"])
        merged["category"] = str(merged["category"]).strip()
        merged["description"] = (merged["description"] or "").strip()
        sets = ", ".join(f"{key} = ?" for key in fields)
        values = [merged[key] for key in fields] + [id]
        where = "id = ?"
        if user is not None:
            where += " AND user = ?"
            values.append(user)
        try:
            cur = conn.execute(f"UPDATE expenses SET {sets} WHERE {where}", values)
            conn.commit()
            return cur.rowcount > 0
        except sqlite3.IntegrityError:
            return False
    finally:
        conn.close()


def delete_expense(id, user=None):
    conn = get_connection()
    try:
        sql, args = "DELETE FROM expenses WHERE id = ?", [id]
        if user is not None:
            sql += " AND user = ?"
            args.append(user)
        cur = conn.execute(sql, args)
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def add_shared(date, description, amount, paid_by, user=None):
    amount = _check_amount(amount)
    _check_date(date)
    paid_by = str(paid_by or "").strip()
    if not paid_by:
        raise ValueError("Paid by cannot be empty")
    conn = get_connection()
    try:
        cur = conn.execute("INSERT INTO shared(date, description, amount, paid_by, user) VALUES (?, ?, ?, ?, ?)",
                           (date, (description or "").strip(), amount, paid_by, user))
        conn.commit()
        return cur.lastrowid
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()


def get_shared(user=None):
    query = "SELECT id, date, description, amount, paid_by FROM shared"
    params = []
    if user is not None:
        query += " WHERE user = ?"
        params.append(user)
    query += " ORDER BY date DESC, id DESC"
    conn = get_connection()
    try:
        df = pd.read_sql_query(query, conn, params=params)
    finally:
        conn.close()
    return df.reindex(columns=SHARED_COLUMNS)


def clear_all(user=None):
    conn = get_connection()
    try:
        if user is None:
            conn.execute("DELETE FROM expenses")
            conn.execute("DELETE FROM shared")
        else:
            conn.execute("DELETE FROM expenses WHERE user = ?", (user,))
            conn.execute("DELETE FROM shared WHERE user = ?", (user,))
        conn.commit()
    finally:
        conn.close()


def export_csv(df):
    return df.to_csv(index=False)
