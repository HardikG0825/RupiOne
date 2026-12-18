"""Bank statement importer and auto-categorizer.

Expected CSV columns (case-insensitive):
    Date (DD-MM-YYYY), Description, Debit
Optional columns:
    Credit, Balance
"""

import re

import pandas as pd

import db

KEYWORDS = {
    "Food": [
        "swiggy", "zomato", "dominos", "mess", "cafe", "restaurant",
        "kfc", "mcdonalds", "canteen", "bakery", "chai", "pizza", "biryani",
    ],
    "Transport": [
        "uber", "ola", "rapido", "pmpml", "metro", "irctc",
        "petrol", "redbus", "auto",
    ],
    "Shopping": [
        "amazon", "flipkart", "myntra", "meesho", "ajio",
        "bigbasket", "dmart", "blinkit", "zepto",
    ],
    "Bills": [
        "jio", "airtel", "bsnl", "electricity", "rent", "recharge",
        "broadband", "wifi",
    ],
    "Entertainment": [
        "netflix", "spotify", "bookmyshow", "hotstar", "pvr", "movie",
    ],
    "Health": [
        "pharmacy", "apollo", "medical", "hospital", "clinic", "gym",
    ],
    "Education": [
        "udemy", "stationery", "xerox", "college", "books", "coursera",
    ],
}

CATEGORIES = list(KEYWORDS.keys()) + ["Other"]
UI_CATEGORIES = list(KEYWORDS.keys()) + ["Rent", "Groceries", "Other"]


def categorize(description):
    """Return the category for a description, or 'Other'."""
    if description is None or (isinstance(description, float) and pd.isna(description)):
        return "Other"
    text = str(description).lower()
    for category, words in KEYWORDS.items():
        for word in words:
            # \b matches whole words, so "ola" does not match "cola"
            if re.search(rf"\b{re.escape(word)}\b", text):
                return category
    return "Other"


def _parse_debit(raw_value):
    """Parse a Debit cell. Returns float amount, or None if credit/empty/zero."""
    if pd.isna(raw_value):
        return None
    cleaned = str(raw_value).strip()
    if not cleaned:
        return None
    cleaned = (
        cleaned.replace(",", "")
        .replace("₹", "")
        .replace("Rs.", "")
        .replace("Rs", "")
        .strip()
    )
    if not cleaned:
        return None
    amount = float(cleaned)
    if amount != amount or amount in (float("inf"), float("-inf")):
        raise ValueError("invalid debit amount")
    if amount == 0:
        return None
    if amount < 0:
        raise ValueError("negative amount")
    return amount


def import_csv(file, user=None):
    """Import a CSV with Date, Description and Debit columns (DD-MM-YYYY)."""
    summary = {"added": 0, "duplicates": 0, "skipped_credits": 0, "errors": []}

    try:
        if hasattr(file, "seek"):
            file.seek(0)
        df = pd.read_csv(file)
    except pd.errors.EmptyDataError:
        summary["errors"].append("The uploaded CSV file is empty.")
        return summary
    except Exception:
        summary["errors"].append(
            "Could not read file. Please upload a valid bank statement CSV."
        )
        return summary

    if df.empty and len(df.columns) == 0:
        summary["errors"].append("The uploaded CSV file is empty.")
        return summary

    df.columns = [str(c).strip().lower() for c in df.columns]
    missing = {"date", "description", "debit"} - set(df.columns)
    if missing:
        summary["errors"].append(f"Missing columns: {', '.join(sorted(missing))}")
        return summary

    for i, row in df.iterrows():
        try:
            amount = _parse_debit(row["debit"])
            if amount is None:
                summary["skipped_credits"] += 1
                continue

            parsed_date = pd.to_datetime(row["date"], dayfirst=True, errors="raise")
            if pd.isna(parsed_date):
                raise ValueError("invalid date")
            date_str = parsed_date.strftime("%Y-%m-%d")

            raw_desc = row["description"]
            desc = "" if pd.isna(raw_desc) else str(raw_desc).strip()

            category = categorize(desc)
            new_id = db.add_expense(
                date_str,
                amount,
                category,
                desc,
                source="import",
                user=user,
            )
            if new_id is None:
                summary["duplicates"] += 1
            else:
                summary["added"] += 1
        except Exception as exc:
            summary["errors"].append(f"Row {i + 2}: {exc}")

    return summary