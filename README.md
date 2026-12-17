
# Smart Expense Tracker

A team project for recording expenses, importing bank statements and tracking spending.

## Features

- Add expenses with date, amount and category.
- View expense history.
- Filter expenses by month.
- Delete expenses using their ID.
- Import bank statements through CSV.
- Automatically categorize transactions.
- Detect duplicate transactions.
- Skip credit transactions.
- View spending analytics (Day 3).
- Split shared expenses (Day 3).

## CSV Format

Required columns:

| Column | Description |
|---|---|
| Date | DD-MM-YYYY |
| Description | Transaction details |
| Debit | Expense amount |

## Project Structure

- apps/app.py - Streamlit dashboard
- db.py - SQLite database
- importer.py - CSV importer and categorizer
- requirements.txt - Dependencies

## Installation

pip install -r requirements.txt

## Run

streamlit run apps/app.py

## CSV Import

Upload a bank statement CSV in the Import tab. Each expense row is categorized automatically and saved. Rows already in the database are skipped.

### Supported CSV format

Columns (the header names are case-insensitive):

| Column | Required | Notes |
|---|---|---|
| Date | Yes | Day first, for example `15-01-2025` |
| Description | Yes | Used to guess the category |
| Debit | Yes | Money spent. If empty, the row is treated as a credit and skipped |
| Credit | No | Ignored |
| Balance | No | Ignored |

Example:

    Date,Description,Debit,Credit,Balance
    15-01-2025,UPI-SWIGGY-9876,250,,9750

### Import report

After each import you see:

- **added**: new expenses saved
- **duplicates**: rows already in the database (same date, amount and description)
- **skipped_credits**: rows with no debit amount (money received)
- **errors**: rows that could not be read (bad date, negative amount, missing column), each with its row number

### How categories work

The description is converted to lowercase and checked against a keyword dictionary (`KEYWORDS` in `importer.py`). The first keyword found decides the category: Food, Transport, Shopping, Bills, Entertainment, Health or Education. If nothing matches, the category is Other.

### Adding a keyword

Open `importer.py`, find `KEYWORDS`, and add the merchant word to its category's list, for example:

    "Transport": ["uber", "ola", "rapido"],

Use the merchant's name (`rapido`), not a full bank description. Keywords match whole words only, so `ola` does not match `cola`.

### Known limitation

Only one bank format is supported (the columns listed above). A statement with a different layout must be converted first.