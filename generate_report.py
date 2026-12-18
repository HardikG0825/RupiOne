"""Generate a formatted Microsoft Word (.docx) project report for RupiOne."""

from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor


def add_styled_table(doc, headers, rows):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    hdr_cells = table.rows[0].cells
    for idx, text in enumerate(headers):
        run = hdr_cells[idx].paragraphs[0].add_run(text)
        run.bold = True
        run.font.size = Pt(10)

    for row_data in rows:
        cells = table.add_row().cells
        for idx, value in enumerate(row_data):
            run = cells[idx].paragraphs[0].add_run(str(value))
            run.font.size = Pt(9.5)

    doc.add_paragraph()


def build_report(output_file="RupiOne_Project_Report.docx"):
    doc = Document()

    # Base font styling
    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(11)

    # ------------------------------------------------------------------
    # Cover / Title Section
    # ------------------------------------------------------------------
    title = doc.add_heading("RupiOne — Smart Expense Tracker", level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    subtitle = doc.add_paragraph(
        "Complete Project Report: Architecture, Audit, Implementation & Testing"
    )
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.runs[0].italic = True
    subtitle.runs[0].font.size = Pt(13)
    subtitle.runs[0].font.color.rgb = RGBColor(0x47, 0x55, 0x69)

    meta = doc.add_paragraph(
        f"Technology Stack: Python, Streamlit, SQLite, pandas, matplotlib, unittest\n"
        f"Report Date: {date.today().strftime('%d %B %Y')}"
    )
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_heading("Team Members", level=2)
    add_styled_table(
        doc,
        ["Name", "Role", "Owned Files"],
        [
            ["Hardik", "Team Lead & Database", "db.py, seed_demo.py"],
            ["Prityesh", "CSV Importer & Categorizer", "importer.py, sample_data/statement.csv"],
            ["Pratham", "Analytics & Charts", "analytics.py"],
            ["Hari", "Bill Splitter & Testing", "splitter.py, tests/"],
            ["Gaurav", "Dashboard UI & Documentation", "apps/app.py, README.md, requirements.txt"],
        ],
    )

    doc.add_page_break()

    # ------------------------------------------------------------------
    # 1. Executive Summary & Problem Statement
    # ------------------------------------------------------------------
    doc.add_heading("1. Executive Summary & Problem Statement", level=1)
    doc.add_paragraph(
        "Students and shared-flat roommates often lose track of daily UPI and cash expenses, "
        "overspend before month-end, struggle to organize raw bank statements, and face awkwardness "
        "when settling shared bills. RupiOne solves these problems by answering four questions:"
    )
    for item in [
        "Where did my money go? — Category breakdowns, searchable logs, and charts.",
        "Will I overspend this month? — Daily-pace month-end spending projection and alerts.",
        "Can I load my bank statement automatically? — CSV import with auto-categorization and duplicate skipping.",
        "Who owes whom in our room? — Equal expense splitting with minimal settlement transfers.",
    ]:
        doc.add_paragraph(item, style="List Bullet")

    # ------------------------------------------------------------------
    # 2. System Architecture
    # ------------------------------------------------------------------
    doc.add_heading("2. System Architecture & Module Design", level=1)
    doc.add_paragraph(
        "RupiOne follows a clean layered architecture separating presentation (Streamlit), "
        "business logic (pure Python modules), and persistence (SQLite). The frontend contains "
        "no direct SQL queries, and backend logic modules contain no Streamlit UI code."
    )
    add_styled_table(
        doc,
        ["Module", "Responsibility", "Key Functions"],
        [
            ["apps/app.py", "9-screen Streamlit UI", "Auth, Dashboard, Add, Manage, Import, Analytics, Shared, Export, Settings"],
            ["db.py", "SQLite storage, migrations & auth", "init_db, backup_db, create_user, authenticate, add/get/update/delete_expense, shared CRUD, export_csv"],
            ["importer.py", "Bank CSV parser & categorizer", "categorize, import_csv"],
            ["analytics.py", "KPIs, projections & charts", "days_in_month, project_month_end, budget_status, monthly_summary, monthly_trend, month_report, pie/bar/trend/projection_chart"],
            ["splitter.py", "Equal split & debt minimizer", "compute_balances, get_balances_from_db, settle, settlements_text"],
            ["seed_demo.py", "2-month demo dataset loader", "seed"],
        ],
    )

    # ------------------------------------------------------------------
    # 3. Database Schema & Security
    # ------------------------------------------------------------------
    doc.add_heading("3. Database Schema, Isolation & Security", level=1)
    doc.add_paragraph(
        "All data persists locally in expenses.db using parameterized SQLite queries (? placeholders) "
        "to prevent SQL injection. Legacy single-user databases are automatically backed up via "
        "backup_db() and migrated inside a transaction without data loss."
    )
    add_styled_table(
        doc,
        ["Table", "Primary Key", "Unique Constraint & Isolation", "Key Columns"],
        [
            ["users", "username (NOCASE)", "Unique lowercase username; 'local' reserved", "username, display_name, password_hash, failed_attempts, default_budget"],
            ["expenses", "id (AUTOINCREMENT)", "UNIQUE(user, date, amount, description)", "id, date, amount (>0), category, description, source, user"],
            ["shared", "id (AUTOINCREMENT)", "UNIQUE(user, date, description, amount, paid_by)", "id, date, description, amount (>0), paid_by, user"],
        ],
    )
    doc.add_paragraph(
        "Security controls include PBKDF2-SHA256 password hashing (240,000 iterations), "
        "constant-time verification via hmac.compare_digest, account lockout after 5 failed attempts, "
        "input validation (positive finite amounts, YYYY-MM-DD dates, 250-char description limit), "
        "and strict WHERE user = ? isolation on all reads, updates, and deletes."
    )

    # ------------------------------------------------------------------
    # 4. Core Features & Algorithms
    # ------------------------------------------------------------------
    doc.add_heading("4. Core Features & Algorithms", level=1)

    doc.add_heading("4.1 Bank CSV Auto-Categorization", level=2)
    doc.add_paragraph(
        "Descriptions are lowercased and matched using whole-word regex boundaries (\\bword\\b) "
        "across 7 categories (Food, Transport, Shopping, Bills, Entertainment, Health, Education), "
        "defaulting to Other. Whole-word boundaries prevent false positives (e.g., 'ola' does not match 'cola'). "
        "Empty or zero debit cells are counted as skipped credits, formatted numbers (commas / ₹) are cleaned, "
        "and malformed rows are reported with row numbers."
    )

    doc.add_heading("4.2 Month-End Budget Projection", level=2)
    doc.add_paragraph(
        "Projected spend is calculated as: projected = (spent / day_of_month) * days_in_month. "
        "Budget status returns 'OVERSPEND' when projected > budget and 'OK' otherwise, while the UI "
        "distinguishes On Track, At Risk (projected overspend), and Over Budget (already exceeded), "
        "alongside optional per-category spending alerts."
    )

    doc.add_heading("4.3 Greedy Minimal Settlement Algorithm", level=2)
    doc.add_paragraph(
        "Each participant's net balance is computed as (paid - total / n). Positive balances represent "
        "creditors and negative balances represent debtors. A greedy two-pointer algorithm repeatedly matches "
        "the largest debtor with the largest creditor using a 0.005 rounding tolerance to minimize transfers."
    )

    # ------------------------------------------------------------------
    # 5. Project Audit & Resolved Defects
    # ------------------------------------------------------------------
    doc.add_heading("5. Project Audit & Key Defects Resolved", level=1)
    add_styled_table(
        doc,
        ["Area", "Issue Found During Audit", "Fix Implemented"],
        [
            ["Frontend Integration", "app.py passed user=user to import_csv(file) causing TypeError; status checked 'Over budget' instead of 'OVERSPEND'.", "Added optional user=None to import_csv; aligned status banners; redesigned 9 clean screens; closed Matplotlib figures."],
            ["Database Schema", "Missing per-user UNIQUE constraints broke duplicate skipping; no delete_shared/update_shared.", "Added per-user UNIQUE constraints, automatic backup/migration, and shared CRUD."],
            ["Importer", "Typo n=['Other'] excluded 'Other' from CATEGORIES; missing sample_data/statement.csv.", "Fixed CATEGORIES, cleaned Debit strings, and restored 38-row statement.csv."],
            ["Splitter", "Module executed demo prints on import; get_balances_from_db lacked user isolation.", "Moved demo under __main__; added user=None and participant validation."],
            ["Test Suite", "tests/test_db.py referenced an unmerged SQLAlchemy API (get_engine/sa).", "Aligned test_db.py to sqlite3 and expanded suite to 62 tests across 4 files."],
        ],
    )

    # ------------------------------------------------------------------
    # 6. Testing & Quality Assurance
    # ------------------------------------------------------------------
    doc.add_heading("6. Testing & Quality Assurance", level=1)
    add_styled_table(
        doc,
        ["Test Module", "Test Count", "Coverage"],
        [
            ["tests/test_analytics.py", "13", "Projections, budget status, category alerts, trends, empty/single-category charts"],
            ["tests/test_db.py", "27", "Validation, CRUD, per-user duplicates, isolation, auth lockout, settings, migration backup"],
            ["tests/test_importer.py", "8", "Duplicate skipping, credit skipping, errors, currency parsing, word boundaries, sample CSV"],
            ["tests/test_splitter.py", "14", "Equal splits, rounding, invalid participants, DB isolation, validation, categorizer"],
        ],
    )

    results_path = Path("test_results.txt")
    if results_path.exists():
        doc.add_heading("Recorded Test Output (test_results.txt)", level=2)
        raw_text = results_path.read_text(encoding="utf-8", errors="replace").strip()
        p = doc.add_paragraph()
        run = p.add_run(raw_text)
        run.font.name = "Consolas"
        run.font.size = Pt(8.5)
    else:
        doc.add_paragraph(
            "Note: test_results.txt was not found in the current directory. Run "
            "'python -m unittest discover tests -v' before regenerating to embed live results."
        )

    # ------------------------------------------------------------------
    # 7. Future Scope
    # ------------------------------------------------------------------
    doc.add_heading("7. Future Scope", level=1)
    for item in [
        "Receipt OCR extraction using pytesseract.",
        "Support for multiple bank CSV and Excel statement formats.",
        "Separating fixed recurring costs (rent, tuition) from variable daily spending in projections.",
        "Unequal / percentage-based shared expense splitting.",
    ]:
        doc.add_paragraph(item, style="List Bullet")

    doc.save(output_file)
    print(f"Word report generated successfully: {output_file}")


if __name__ == "__main__":
    build_report()