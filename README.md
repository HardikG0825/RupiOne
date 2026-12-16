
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
