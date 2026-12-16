# Smart Expense Tracker

A team project for recording expenses, importing bank statements, analysing monthly spending, and splitting shared costs.

## Features

- Add an expense with date, amount, category, and description
- Import a CSV bank statement (coming on Day 2)
- View spending analytics and budget predictions (coming on Day 3)
- Split shared expenses (coming on Day 3)

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run

```powershell
streamlit run app.py
```

## Project files

- `app.py` - Streamlit user interface
- `db.py` - database functions supplied by the database teammate
- `importer.py` - CSV import functions
- `analytics.py` - reports and charts
- `splitter.py` - shared-expense calculations
