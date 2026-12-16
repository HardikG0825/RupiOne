
"""Streamlit dashboard for the Smart Expense Tracker."""

from __future__ import annotations

import sys
from pathlib import Path
from datetime import date

import streamlit as st

# Make root-level db.py and importer.py accessible.
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import db

try:
    import importer
except ImportError:
    importer = None


CATEGORIES = [
    "Food", "Transport", "Shopping", "Bills",
    "Entertainment", "Health", "Education", "Other"
]


def add_expense_form():
    st.subheader("Add an expense")

    with st.form("add_expense_form", clear_on_submit=True):
        expense_date = st.date_input("Date", value=date.today())
        amount = st.number_input(
            "Amount (Rs.)", min_value=0.0, step=10.0
        )
        category = st.selectbox("Category", CATEGORIES)
        description = st.text_input("Description")
        submitted = st.form_submit_button("Save expense")

    if submitted:
        if amount <= 0:
            st.error("Amount must be greater than zero.")
            return

        try:
            new_id = db.add_expense(
                str(expense_date), amount, category, description
            )

            if new_id is None:
                st.info("Duplicate expense skipped.")
            else:
                st.success("Expense saved successfully!")

        except Exception as error:
            st.error(f"Could not save expense: {error}")


def expense_history():
    st.subheader("Expense History")

    try:
        expenses = db.get_expenses()

        if expenses.empty:
            st.info("No expenses recorded yet.")
            return

        months = sorted(
            expenses["date"].astype(str).str[:7].unique().tolist(),
            reverse=True
        )

        selected_month = st.selectbox(
            "Filter by month",
            ["All months"] + months
        )

        if selected_month != "All months":
            filtered = expenses[
                expenses["date"].astype(str).str.startswith(selected_month)
            ]
        else:
            filtered = expenses

        st.metric("Total expenses", len(filtered))
        st.metric(
            "Total spending",
            f"Rs. {filtered['amount'].sum():,.2f}"
        )

        st.dataframe(filtered, use_container_width=True, hide_index=True)

        st.divider()
        st.subheader("Delete an expense")

        expense_id = st.number_input(
            "Enter Expense ID",
            min_value=1,
            step=1
        )

        if st.button("Delete expense", type="primary"):
            deleted = db.delete_expense(int(expense_id))

            if deleted:
                st.session_state["delete_message"] = (
                    f"Expense #{int(expense_id)} deleted successfully."
                )
            else:
                st.session_state["delete_message"] = (
                    "Expense ID not found."
                )

            st.rerun()

        message = st.session_state.get("delete_message")
        if message:
            st.success(message)
            del st.session_state["delete_message"]

    except Exception as error:
        st.error(f"Could not load expense history: {error}")


def import_statement():
    st.subheader("Import Bank Statement")

    st.write(
        "Upload a CSV containing Date, Description and Debit columns."
    )

    st.caption("Expected date format: DD-MM-YYYY.")

    uploaded_file = st.file_uploader(
        "Choose bank statement",
        type=["csv"],
        key="bank_statement"
    )

    if uploaded_file is not None:
        if st.button("Import CSV", type="primary"):
            if importer is None:
                st.error("Could not load importer.py.")
                return

            summary = importer.import_csv(uploaded_file)
            st.session_state["import_summary"] = summary
            st.rerun()

    summary = st.session_state.get("import_summary")

    if summary:
        st.divider()
        st.subheader("Import Results")

        col1, col2 = st.columns(2)
        col1.metric("Added", summary["added"])
        col2.metric("Duplicates", summary["duplicates"])

        col3, col4 = st.columns(2)
        col3.metric("Skipped credits", summary["skipped_credits"])
        col4.metric("Errors", len(summary["errors"]))

        if summary["errors"]:
            with st.expander("View import errors"):
                for error in summary["errors"]:
                    st.warning(error)

        else:
            st.success("CSV import completed successfully!")


def main():
    st.set_page_config(
        page_title="Smart Expense Tracker",
        page_icon="💸",
        layout="wide"
    )

    st.title("💸 Smart Expense Tracker")
    st.caption("Record, review and understand your spending.")

    try:
        db.init_db()
    except Exception as error:
        st.error(f"Database initialization failed: {error}")
        return

    tab_add, tab_history, tab_import, tab_analytics, tab_split = st.tabs(
        [
            "Add Expense",
            "Expense History",
            "Import",
            "Analytics",
            "Split"
        ]
    )

    with tab_add:
        add_expense_form()

    with tab_history:
        expense_history()

    with tab_import:
        import_statement()

    with tab_analytics:
        st.subheader("Spending Analytics")
        st.info("Charts and budget predictions are planned for Day 3.")

    with tab_split:
        st.subheader("Shared Expenses")
        st.info("Shared expense splitting is planned for Day 3.")


if __name__ == "__main__":
    main()
