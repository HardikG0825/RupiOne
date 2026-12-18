"""RupiOne database layer: SQLite storage, migrations, accounts, and CRUD."""

import hashlib
import hmac
import re
import secrets
import sqlite3
from datetime import datetime
from pathlib import Path

import pandas as pd

DB_FILE = str(Path(__file__).resolve().with_name("expenses.db"))
EXPENSE_COLUMNS = ["id", "date", "amount", "category", "description", "source"]
SHARED_COLUMNS = ["id", "date", "description", "amount", "paid_by"]
ALLOWED_EXPENSE_FIELDS = {"date", "amount", "category", "description"}
ALLOWED_SHARED_FIELDS = {"date", "description", "amount", "paid_by"}

_HASH_ITERATIONS = 240_000
MAX_ATTEMPTS = 5
MAX_DESCRIPTION_LEN = 250
LOCAL_USER = "local"
RESERVED_USERNAMES = {LOCAL_USER}


def configure(url=None):
    """Accept optional URL for compatibility; this project uses local SQLite."""
    if url:
        raise ValueError(
            "RupiOne uses local SQLite only; remove any external database URL."
        )


def storage_kind():
    """Return active storage backend name."""
    return "sqlite"


def get_connection():
    """Open a SQLite connection to DB_FILE with Row factory."""
    conn = sqlite3.connect(DB_FILE, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def backup_db(backup_path=None):
    """Create a safe online SQLite backup if DB_FILE exists and is non-empty."""
    src_path = Path(DB_FILE)
    if not src_path.exists() or src_path.stat().st_size == 0:
        return None

    if backup_path is None:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = str(src_path.with_name(f"{src_path.name}.{stamp}.bak"))

    src_conn = sqlite3.connect(str(src_path), timeout=30)
    dst_conn = sqlite3.connect(backup_path, timeout=30)
    try:
        src_conn.backup(dst_conn)
    finally:
        dst_conn.close()
        src_conn.close()
    return backup_path


def _columns(conn, table):
    return {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}


def _table_ddl(conn, table):
    row = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = ?",
        (table,),
    ).fetchone()
    return (row[0] or "") if row else ""


def _has_normalized_unique(ddl, expected_clause):
    compact = re.sub(r"\s+", "", ddl.lower())
    return expected_clause in compact


def _create_users_table(conn):
    conn.execute(
        """CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY COLLATE NOCASE,
            display_name TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            failed_attempts INTEGER NOT NULL DEFAULT 0,
            default_budget REAL NOT NULL DEFAULT 18000.0,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )"""
    )


def _create_expenses_table(conn, name="expenses"):
    conn.execute(
        f"""CREATE TABLE IF NOT EXISTS {name} (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            amount REAL NOT NULL CHECK(amount > 0),
            category TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            source TEXT NOT NULL DEFAULT 'manual',
            user TEXT NOT NULL DEFAULT '{LOCAL_USER}',
            UNIQUE(user, date, amount, description)
        )"""
    )


def _create_shared_table(conn, name="shared"):
    conn.execute(
        f"""CREATE TABLE IF NOT EXISTS {name} (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            amount REAL NOT NULL CHECK(amount > 0),
            paid_by TEXT NOT NULL,
            user TEXT NOT NULL DEFAULT '{LOCAL_USER}',
            UNIQUE(user, date, description, amount, paid_by)
        )"""
    )


def init_db():
    """Create tables and safely migrate legacy databases without data loss."""
    conn = get_connection()
    try:
        _create_users_table(conn)
        _create_expenses_table(conn)
        _create_shared_table(conn)

        user_cols = _columns(conn, "users")
        if "failed_attempts" not in user_cols:
            conn.execute(
                "ALTER TABLE users ADD COLUMN failed_attempts INTEGER NOT NULL DEFAULT 0"
            )
        if "default_budget" not in user_cols:
            conn.execute(
                "ALTER TABLE users ADD COLUMN default_budget REAL NOT NULL DEFAULT 18000.0"
            )

        exp_ddl = _table_ddl(conn, "expenses")
        sh_ddl = _table_ddl(conn, "shared")
        needs_exp_rebuild = not _has_normalized_unique(
            exp_ddl, "unique(user,date,amount,description)"
        )
        needs_sh_rebuild = not _has_normalized_unique(
            sh_ddl, "unique(user,date,description,amount,paid_by)"
        )

        if needs_exp_rebuild or needs_sh_rebuild:
            backup_db()
            conn.execute("BEGIN IMMEDIATE")
            if needs_exp_rebuild:
                if "user" not in _columns(conn, "expenses"):
                    conn.execute(
                        f"ALTER TABLE expenses ADD COLUMN user TEXT DEFAULT '{LOCAL_USER}'"
                    )
                conn.execute("DROP TABLE IF EXISTS expenses_new")
                _create_expenses_table(conn, name="expenses_new")
                conn.execute(
                    f"""INSERT INTO expenses_new
                        (id, date, amount, category, description, source, user)
                        SELECT MIN(id),
                               date,
                               amount,
                               category,
                               TRIM(COALESCE(description, '')),
                               COALESCE(NULLIF(TRIM(source), ''), 'manual'),
                               LOWER(TRIM(COALESCE(NULLIF(TRIM(user), ''), '{LOCAL_USER}')))
                        FROM expenses
                        GROUP BY LOWER(TRIM(COALESCE(NULLIF(TRIM(user), ''), '{LOCAL_USER}'))),
                                 date,
                                 amount,
                                 TRIM(COALESCE(description, ''))"""
                )
                conn.execute("DROP TABLE expenses")
                conn.execute("ALTER TABLE expenses_new RENAME TO expenses")

            if needs_sh_rebuild:
                if "user" not in _columns(conn, "shared"):
                    conn.execute(
                        f"ALTER TABLE shared ADD COLUMN user TEXT DEFAULT '{LOCAL_USER}'"
                    )
                conn.execute("DROP TABLE IF EXISTS shared_new")
                _create_shared_table(conn, name="shared_new")
                conn.execute(
                    f"""INSERT INTO shared_new
                        (id, date, description, amount, paid_by, user)
                        SELECT MIN(id),
                               date,
                               TRIM(COALESCE(description, '')),
                               amount,
                               TRIM(paid_by),
                               LOWER(TRIM(COALESCE(NULLIF(TRIM(user), ''), '{LOCAL_USER}')))
                        FROM shared
                        GROUP BY LOWER(TRIM(COALESCE(NULLIF(TRIM(user), ''), '{LOCAL_USER}'))),
                                 date,
                                 TRIM(COALESCE(description, '')),
                                 amount,
                                 TRIM(paid_by)"""
                )
                conn.execute("DROP TABLE shared")
                conn.execute("ALTER TABLE shared_new RENAME TO shared")

        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_expenses_user_date ON expenses(user, date)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_shared_user_date ON shared(user, date)"
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ============================================================================
# VALIDATION HELPERS
# ============================================================================

def _norm_user(user):
    """Normalize user identifier; None maps to 'local', blank strings raise."""
    if user is None:
        return LOCAL_USER
    clean = str(user).strip().lower()
    if not clean:
        raise ValueError("User cannot be empty")
    return clean


def _check_date(date_str):
    text = str(date_str or "").strip()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        raise ValueError("Date must be in YYYY-MM-DD format")
    try:
        datetime.strptime(text, "%Y-%m-%d")
    except ValueError:
        raise ValueError("Date must be in YYYY-MM-DD format")
    return text


def _check_amount(amount):
    try:
        value = float(amount)
    except (TypeError, ValueError):
        raise ValueError("Amount must be a number")
    if value != value or value in (float("inf"), float("-inf")) or value <= 0:
        raise ValueError("Amount must be greater than zero")
    return round(value, 2)


def _check_description(description):
    text = "" if description is None else str(description).strip()
    if len(text) > MAX_DESCRIPTION_LEN:
        raise ValueError(
            f"Description cannot exceed {MAX_DESCRIPTION_LEN} characters"
        )
    return text


def validate_expense(amount, category, date_str):
    """Validate expense amount, category, and date; return float amount."""
    amount = _check_amount(amount)
    if not str(category or "").strip():
        raise ValueError("Category cannot be empty")
    _check_date(date_str)
    return amount


# ============================================================================
# USER ACCOUNTS & AUTHENTICATION
# ============================================================================

def _password_hash(password, salt=None, iterations=None):
    salt = salt or secrets.token_bytes(16)
    iters = iterations or _HASH_ITERATIONS
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iters)
    return f"pbkdf2_sha256${iters}${salt.hex()}${digest.hex()}"


def _password_matches(password, stored):
    try:
        parts = str(stored).split("$")
        if len(parts) == 4 and parts[0] == "pbkdf2_sha256":
            iters = int(parts[1])
            salt = bytes.fromhex(parts[2])
            expected = parts[3]
            candidate = _password_hash(password, salt=salt, iterations=iters).split("$")[3]
            return hmac.compare_digest(candidate, expected)
        if len(parts) == 2:
            # Backward compatibility for legacy salt$digest hashes.
            salt = bytes.fromhex(parts[0])
            expected = parts[1]
            digest = hashlib.pbkdf2_hmac(
                "sha256", password.encode("utf-8"), salt, 240_000
            ).hex()
            return hmac.compare_digest(digest, expected)
        return False
    except (ValueError, TypeError):
        return False


def create_user(username, password, display_name=""):
    """Create a new user account and return the normalized username."""
    clean_user = str(username or "").strip().lower()
    raw_password = str(password or "")
    clean_display = str(display_name or "").strip() or clean_user

    if clean_user in RESERVED_USERNAMES or not re.fullmatch(
        r"[a-z0-9._-]{3,30}", clean_user
    ):
        raise ValueError(
            "Username must be 3-30 characters using letters, numbers, dot, dash or underscore."
        )
    if len(raw_password) < 8:
        raise ValueError("Password must be at least 8 characters.")

    init_db()
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO users(username, display_name, password_hash) VALUES (?, ?, ?)",
            (clean_user, clean_display, _password_hash(raw_password)),
        )
        conn.commit()
        return clean_user
    except sqlite3.IntegrityError:
        raise ValueError("That username is already taken.")
    finally:
        conn.close()


def authenticate(username, password):
    """Verify credentials; return {'username', 'display_name'} or None."""
    init_db()
    clean_user = str(username or "").strip().lower()
    if not clean_user:
        return None

    conn = get_connection()
    try:
        row = conn.execute(
            """SELECT username, display_name, password_hash, failed_attempts
               FROM users WHERE username = ? COLLATE NOCASE""",
            (clean_user,),
        ).fetchone()
        if row is None:
            return None
        if int(row["failed_attempts"]) >= MAX_ATTEMPTS:
            raise ValueError(
                "Account locked due to too many failed login attempts."
            )
        if not _password_matches(str(password or ""), row["password_hash"]):
            conn.execute(
                "UPDATE users SET failed_attempts = failed_attempts + 1 WHERE username = ? COLLATE NOCASE",
                (clean_user,),
            )
            conn.commit()
            return None
        if int(row["failed_attempts"]) != 0:
            conn.execute(
                "UPDATE users SET failed_attempts = 0 WHERE username = ? COLLATE NOCASE",
                (clean_user,),
            )
            conn.commit()
        return {"username": row["username"], "display_name": row["display_name"]}
    finally:
        conn.close()


def change_password(username, old_password, new_password):
    """Update a user's password after verifying their current password."""
    clean_user = _norm_user(username)
    if len(str(new_password or "")) < 8:
        raise ValueError("New password must be at least 8 characters.")

    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT password_hash FROM users WHERE username = ? COLLATE NOCASE",
            (clean_user,),
        ).fetchone()
        if row is None or not _password_matches(
            str(old_password or ""), row["password_hash"]
        ):
            raise ValueError("Current password is incorrect.")
        conn.execute(
            "UPDATE users SET password_hash = ?, failed_attempts = 0 WHERE username = ? COLLATE NOCASE",
            (_password_hash(str(new_password)), clean_user),
        )
        conn.commit()
    finally:
        conn.close()


def get_user_settings(username):
    """Return profile settings dict for a registered user."""
    clean_user = _norm_user(username)
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT username, display_name, default_budget FROM users WHERE username = ? COLLATE NOCASE",
            (clean_user,),
        ).fetchone()
        if row is None:
            raise ValueError("User not found.")
        return {
            "username": row["username"],
            "display_name": row["display_name"],
            "default_budget": float(row["default_budget"]),
        }
    finally:
        conn.close()


def update_user_settings(username, display_name, default_budget=None):
    """Update display name and optional default monthly budget."""
    clean_user = _norm_user(username)
    clean_name = str(display_name or "").strip() or clean_user
    conn = get_connection()
    try:
        if default_budget is not None:
            budget_val = float(default_budget)
            if budget_val < 0:
                raise ValueError("Default budget cannot be negative.")
            cur = conn.execute(
                "UPDATE users SET display_name = ?, default_budget = ? WHERE username = ? COLLATE NOCASE",
                (clean_name, budget_val, clean_user),
            )
        else:
            cur = conn.execute(
                "UPDATE users SET display_name = ? WHERE username = ? COLLATE NOCASE",
                (clean_name, clean_user),
            )
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


# ============================================================================
# EXPENSE CRUD
# ============================================================================

def add_expense(date, amount, category, description="", source="manual", user=None):
    """Insert a validated expense. Returns new id, or None if duplicate."""
    clean_user = _norm_user(user)
    clean_date = _check_date(date)
    clean_amount = validate_expense(amount, category, clean_date)
    clean_category = str(category).strip()
    clean_desc = _check_description(description)
    clean_source = str(source or "manual").strip() or "manual"

    conn = get_connection()
    try:
        cur = conn.execute(
            """INSERT INTO expenses(date, amount, category, description, source, user)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (clean_date, clean_amount, clean_category, clean_desc, clean_source, clean_user),
        )
        conn.commit()
        return cur.lastrowid
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()


def get_expenses(month=None, user=None):
    """Return user's expenses as a DataFrame, optionally filtered by 'YYYY-MM'."""
    clean_user = _norm_user(user)
    query = (
        "SELECT id, date, amount, category, description, source "
        "FROM expenses WHERE user = ?"
    )
    params = [clean_user]

    if month is not None:
        month_text = str(month).strip()
        if not re.fullmatch(r"\d{4}-\d{2}", month_text):
            raise ValueError("Month must be in YYYY-MM format")
        try:
            datetime.strptime(month_text, "%Y-%m")
        except ValueError:
            raise ValueError("Month must be in YYYY-MM format")
        query += " AND date LIKE ?"
        params.append(f"{month_text}%")

    query += " ORDER BY date DESC, id DESC"
    conn = get_connection()
    try:
        df = pd.read_sql_query(query, conn, params=params)
    finally:
        conn.close()
    return df.reindex(columns=EXPENSE_COLUMNS)


def update_expense(id, user=None, **fields):
    """Update allowed fields on a user's expense. Returns True if updated."""
    clean_user = _norm_user(user)
    fields = {k: v for k, v in fields.items() if k in ALLOWED_EXPENSE_FIELDS}
    if not fields:
        return False

    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT date, amount, category, description FROM expenses WHERE id = ? AND user = ?",
            (id, clean_user),
        ).fetchone()
        if row is None:
            return False

        merged = dict(zip(["date", "amount", "category", "description"], row))
        merged.update(fields)
        merged["date"] = _check_date(merged["date"])
        merged["amount"] = validate_expense(
            merged["amount"], merged["category"], merged["date"]
        )
        merged["category"] = str(merged["category"]).strip()
        merged["description"] = _check_description(merged["description"])

        sets = ", ".join(f"{key} = ?" for key in fields)
        values = [merged[key] for key in fields] + [id, clean_user]
        try:
            cur = conn.execute(
                f"UPDATE expenses SET {sets} WHERE id = ? AND user = ?",
                values,
            )
            conn.commit()
            return cur.rowcount > 0
        except sqlite3.IntegrityError:
            return False
    finally:
        conn.close()


def delete_expense(id, user=None):
    """Delete an expense belonging to user. Returns True if deleted."""
    clean_user = _norm_user(user)
    conn = get_connection()
    try:
        cur = conn.execute(
            "DELETE FROM expenses WHERE id = ? AND user = ?",
            (id, clean_user),
        )
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


# ============================================================================
# SHARED EXPENSES CRUD
# ============================================================================

def add_shared(date, description, amount, paid_by, user=None):
    """Insert a validated shared expense. Returns new id, or None if duplicate."""
    clean_user = _norm_user(user)
    clean_date = _check_date(date)
    clean_amount = _check_amount(amount)
    clean_desc = _check_description(description)
    clean_payer = str(paid_by or "").strip()
    if not clean_payer:
        raise ValueError("Paid by cannot be empty")

    conn = get_connection()
    try:
        cur = conn.execute(
            """INSERT INTO shared(date, description, amount, paid_by, user)
               VALUES (?, ?, ?, ?, ?)""",
            (clean_date, clean_desc, clean_amount, clean_payer, clean_user),
        )
        conn.commit()
        return cur.lastrowid
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()


def get_shared(user=None):
    """Return user's shared expenses as a DataFrame."""
    clean_user = _norm_user(user)
    conn = get_connection()
    try:
        df = pd.read_sql_query(
            """SELECT id, date, description, amount, paid_by
               FROM shared WHERE user = ? ORDER BY date DESC, id DESC""",
            conn,
            params=[clean_user],
        )
    finally:
        conn.close()
    return df.reindex(columns=SHARED_COLUMNS)


def update_shared(id, user=None, **fields):
    """Update allowed fields on a shared expense. Returns True if updated."""
    clean_user = _norm_user(user)
    fields = {k: v for k, v in fields.items() if k in ALLOWED_SHARED_FIELDS}
    if not fields:
        return False

    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT date, description, amount, paid_by FROM shared WHERE id = ? AND user = ?",
            (id, clean_user),
        ).fetchone()
        if row is None:
            return False

        merged = dict(zip(["date", "description", "amount", "paid_by"], row))
        merged.update(fields)
        merged["date"] = _check_date(merged["date"])
        merged["description"] = _check_description(merged["description"])
        merged["amount"] = _check_amount(merged["amount"])
        merged["paid_by"] = str(merged["paid_by"] or "").strip()
        if not merged["paid_by"]:
            raise ValueError("Paid by cannot be empty")

        sets = ", ".join(f"{key} = ?" for key in fields)
        values = [merged[key] for key in fields] + [id, clean_user]
        try:
            cur = conn.execute(
                f"UPDATE shared SET {sets} WHERE id = ? AND user = ?",
                values,
            )
            conn.commit()
            return cur.rowcount > 0
        except sqlite3.IntegrityError:
            return False
    finally:
        conn.close()


def delete_shared(id, user=None):
    """Delete a shared expense belonging to user. Returns True if deleted."""
    clean_user = _norm_user(user)
    conn = get_connection()
    try:
        cur = conn.execute(
            "DELETE FROM shared WHERE id = ? AND user = ?",
            (id, clean_user),
        )
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


# ============================================================================
# DATA MANAGEMENT & EXPORT
# ============================================================================

def clear_all(user=None):
    """Delete all personal and shared expenses for user; return deleted expense count."""
    clean_user = _norm_user(user)
    conn = get_connection()
    try:
        exp_cur = conn.execute("DELETE FROM expenses WHERE user = ?", (clean_user,))
        conn.execute("DELETE FROM shared WHERE user = ?", (clean_user,))
        conn.commit()
        return exp_cur.rowcount
    finally:
        conn.close()


def export_csv(df):
    """Serialize a DataFrame to CSV string."""
    return df.to_csv(index=False)