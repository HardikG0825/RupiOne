# RupiOne - Smart Expense Tracker

A student-friendly personal & shared expense tracker built with Python, SQLite, pandas, matplotlib, and Streamlit.
It answers four core questions: **Where did my money go? Will I overspend this month? Can I load my bank statement automatically? Who owes whom in our room?**

## Features

- **Account-Isolated Expense Books**: Register and log in securely (PBKDF2-SHA256 hashing, failed-login lockout, per-user SQLite isolation).
- **Main Dashboard**: Monthly spend, budget, remaining budget, projected month-end spend, budget warning indicators, category charts, monthly trends, and recent transactions.
- **Expense Management**: Add, filter, search, edit, and delete expenses with validation (`amount > 0`, valid `YYYY-MM-DD` date, category required, max 250-char description) and per-user duplicate protection.
- **Bank Statement CSV Import**: Auto-categorizes descriptions, skips credits, cleans formatted currency strings, ignores duplicates per user, and reports row-level errors.
- **Analytics & Reports**: Monthly summaries, month-end projections, optional per-category spending limits, pie/bar/cumulative-projection charts, and downloadable summary CSVs.
- **Shared Expenses / Split Bills**: Track roommate expenses, compute net balances, and calculate the fewest payments needed to settle up.
- **Export & Settings**: Download personal or shared CSVs, update display name/default budget, change password, load demo data in one click, or clear account data safely.

## Screenshots

Capture 6–8 screenshots from your live app into `screenshots/` (`01-auth.png`, `02-dashboard.png`, `03-add-manage.png`, `04-import.png`, `05-analytics.png`, `06-shared-split.png`, `07-tests.png`):

| | |
|---|---|
| ![Auth](screenshots/01-auth.png) **Login & Registration** | ![Dashboard](screenshots/02-dashboard.png) **Main Dashboard & Trends** |
| ![Add](screenshots/03-add-manage.png) **Add & Manage Expenses** | ![Import](screenshots/04-import.png) **Bank CSV Import** |
| ![Analytics](screenshots/05-analytics.png) **Analytics & Budget Warning** | ![Shared](screenshots/06-shared-split.png) **Shared Split & Settlements** |

Test output (`test_results.txt`):

![Tests](screenshots/07-tests.png)

## Setup

```bash
git clone <repo-url>
cd RupiOne
python -m venv .venv
.venv\Scripts\activate       # Windows   (Mac/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python -m streamlit run apps/app.py