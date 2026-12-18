"""Bank statement importer and auto-categorizer."""

import re

import pandas as pd

import db

KEYWORDS = {
    "Food": ["swiggy", "zomato", "dominos", "mess", "cafe", "restaurant",
             "kfc", "mcdonalds", "canteen", "bakery"],
    "Transport": ["uber", "ola", "rapido", "pmpml", "metro", "irctc",
                  "petrol", "redbus"],
    "Shopping": ["amazon", "flipkart", "myntra", "meesho", "ajio",
                 "bigbasket", "dmart", "blinkit"],
    "Bills": ["jio", "airtel", "bsnl", "electricity", "rent", "recharge",
              "broadband"],
    "Entertainment": ["netflix", "spotify", "bookmyshow", "hotstar", "pvr"],
    "Health": ["pharmacy", "apollo", "medical", "hospital", "clinic"],
    "Education": ["udemy", "stationery", "xerox", "college", "books",
                  "coursera"],
}
CATEGORIES = list(KEYWORDS.keys())
n=["Other"]

def categorize(description):
    """Return the category for a description, or 'Other'."""
    text = str(description).lower()
    for category, words in KEYWORDS.items():
        for word in words:
            # \b matches whole words, so "ola" does not match "cola"
            if re.search(rf"\b{word}\b", text):
                return category
    return "Other"

def import_csv(file):
    """Import a CSV with Date, Description and Debit columns (DD-MM-YYYY)."""
    summary = {"added": 0, "duplicates": 0, "skipped_credits": 0, "errors": []}
    try:
        df = pd.read_csv(file)
    except Exception as e:
        summary["errors"].append("Could not read file. Please upload a bank statement CSV.")
        return summary

    df.columns = [c.strip().lower() for c in df.columns]
    missing = {"date", "description", "debit"} - set(df.columns)
    if missing:
        summary["errors"].append(f"Missing columns: {', '.join(sorted(missing))}")
        return summary

    for i, row in df.iterrows():
        try:
            # An empty debit means money came in, so it is not an expense
            if pd.isna(row["debit"]):
                summary["skipped_credits"] += 1
                continue
            amount = float(row["debit"])
            if amount == 0:
                summary["skipped_credits"] += 1
                continue
            if amount < 0:
                raise ValueError("negative amount")

            date = pd.to_datetime(row["date"], dayfirst=True).strftime("%Y-%m-%d")
            desc = str(row["description"])
            new_id = db.add_expense(date, amount, categorize(desc), desc,
                                    source="import")
            if new_id is None:
                summary["duplicates"] += 1
            else:
                summary["added"] += 1
        except Exception as e:
            summary["errors"].append(f"Row {i + 2}: {e}")
    return summary