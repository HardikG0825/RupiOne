# RupiOne - Smart Expense Tracker

A student-friendly expense tracker built with Python, SQLite, pandas, matplotlib and Streamlit.
It answers four questions: **Where did my money go? Will I overspend this month? Can I load my bank statement automatically? Who owes whom in our room?**

## Features

- Add expenses with validation (amount above 0, real date, category required).
- View expenses, filter by month, delete or edit them.
- Import a bank statement CSV: categories are guessed, credits are skipped, duplicates are ignored.
- Analytics: spent, projected month-end spend, overspend warning, per-category limits, pie, bar and budget charts, CSV download.
- Split shared expenses equally: balances and the fewest payments needed to settle up.
- Friendly messages instead of errors when there is no data.
- One-click demo data.

## Screenshots

| | |
|---|---|
| ![Empty](screenshots/01-empty-database.png) **Empty database message** | ![Analytics empty](screenshots/02-analytics-empty.png) **Analytics with no data** |
| ![Analytics](screenshots/03-analytics-warning.png) **Analytics: budget warning and category alert** | ![Rejected](screenshots/04-add-rejected.png) **Negative amount rejected** |
| ![Saved](screenshots/05-add-saved.png) **Good entry saved** | ![Import](screenshots/06-import-first.png) **First CSV import** |
| ![Duplicates](screenshots/07-import-duplicates.png) **Second import: duplicates skipped** | ![Split](screenshots/08-split.png) **Split: who pays whom** |

Test output:

![Tests](screenshots/09-test-output.png)

## Setup

```
git clone <repo-url>
cd RupiOne-main
python -m venv venv
venv\Scripts\activate        # Windows   (Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
streamlit run apps/app.py
```

The app opens at http://localhost:8501. Data is saved in `expenses.db` (created automatically, never committed to Git).

## Usage

1. **Add Expense**: fill the form and press Add. Bad input (zero or negative amount) shows a red message. Below the form you can filter by month, delete an expense by its id, or edit one.
2. **Import**: upload a bank CSV and press Import. You see how many rows were added, skipped as duplicates and skipped as credits.
3. **Analytics**: choose a month and budget. Optional category limits are in the expander. On an empty database press *Load demo data*.
4. **Split**: type the participants (comma separated), add shared expenses, read the balances and "Who pays whom".

Demo data from the command line: `python seed_demo.py`

## CSV Format

Columns (header names are case-insensitive):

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

After each import you see:

- **added**: new expenses saved
- **duplicates**: rows already saved (same date, amount and description)
- **skipped_credits**: rows with no debit amount (money received)
- **errors**: rows that could not be read (bad date, negative amount, missing column), each with its row number

### How categories work

The description is converted to lowercase and checked against a keyword dictionary (`KEYWORDS` in `importer.py`). The first keyword found decides the category: Food, Transport, Shopping, Bills, Entertainment, Health or Education. If nothing matches, the category is Other. To add a keyword, add the merchant word to its category's list in `KEYWORDS`, for example `"Transport": ["uber", "ola", "rapido"]`. Keywords match whole words only, so `ola` does not match `cola`.

Known limitation: only one bank format is supported.

## How prediction works

```
projected month-end spend = spent so far / day of month x days in month
```

Example: Rs 3,000 spent by day 10 of a 30-day month gives 3000 / 10 x 30 = **Rs 9,000**. With a budget of Rs 8,000 the overspend is **Rs 1,000** and the Analytics tab shows a warning.

Limitation: it assumes the same daily spending for the rest of the month, so large one-off costs (rent, fees) early in the month distort it.

## Testing

```
python -m unittest tests.test_analytics tests.test_importer tests.test_splitter -v
```

Full output is in `test_results.txt`. **23 tests, all passing.**

| Check | Tests | Result |
|---|---|---|
| Negative / zero amount, bad date, empty category rejected | `test_negative_amount`, `test_zero_amount`, `test_bad_date`, `test_empty_category` | Pass |
| Categorizer (Food, Transport, Other) | `test_swiggy`, `test_transport`, `test_unknown` | Pass |
| Projection and overspend flag | `test_projection_example`, `test_overspend_flag`, `test_ok_status`, `test_day_zero_raises` | Pass |
| Balances sum to zero, A/B/C example | `test_balances_sum_to_zero`, `test_abc_example` | Pass |
| Empty data and one-category charts | `test_empty_summary`, `test_month_report_empty`, `test_charts_none_on_empty`, `test_charts_work_with_one_category`, `test_projection_chart_empty_month` | Pass |
| Category limit alert, invalid day | `test_month_report_category_alert`, `test_invalid_day_raises` | Pass |
| Duplicates, credits, bad CSV rows | `test_duplicate_skipped`, `test_credit_skipped`, `test_bad_rows_go_to_errors` | Pass |

## Project Structure

```
apps/app.py        Streamlit screens (only calls the modules below)
db.py              SQLite storage, validation, CRUD, shared expenses, CSV export
importer.py        CSV importer and categorizer
analytics.py       Monthly summary, budget projection, charts
splitter.py        Equal split and who-pays-whom
seed_demo.py       Demo data loader
tests/             unittest test files
screenshots/       Images used in this README
requirements.txt   Dependencies
```

## Future Scope

- Receipt OCR with pytesseract
- Multi-user login
- Support for multiple bank statement formats
- Separate fixed costs (rent) from daily spending in the prediction
- Unequal splits

## Team
s
| Name | Role | Files |
|---|---|---|
| Hardik | Team lead, database | db.py, seed_demo.py |
| Prityesh | Importer, categorizer | importer.py |
| Pratham | Analytics, charts | analytics.py |
| Hari | Splitter, testing | splitter.py, tests/ |
| Gaurav | Dashboard, docs | apps/app.py, README.md, requirements.txt |
