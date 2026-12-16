"""Streamlit dashboard for the Smart Expense Tracker."""

from __future__ import annotations

from datetime import date

import streamlit as st

try:
    import db
except ModuleNotFoundError:
    db = None


CATEGORIES = [
    "Food",
    "Transport",
    "Shopping",
    "Bills",
    "Entertainment",
    "Health",
    "Education",
    "Other",
]


def add_expense_form() -> None:
    """Render the Day 1 expense-entry form."""
    st.subheader("Add an expense")
    st.caption("Record a purchase to keep your monthly spending up to date.")

    with st.form("add_expense_form", clear_on_submit=True):
        expense_date = st.date_input("Date", value=date.today())
        amount = st.number_input("Amount (Rs.)", min_value=0.0, step=10.0)
        category = st.selectbox("Category", CATEGORIES)
        description = st.text_input("Description")
        submitted = st.form_submit_button("Save expense")

    if not submitted:
        return

    if amount <= 0:
        st.error("Amount must be greater than zero.")
        return

    if db is None:
        st.warning("The form is ready. Add the team's db.py file to save expenses.")
        return

    try:
        new_id = db.add_expense(str(expense_date), amount, category, description)
    except ValueError as error:
        st.error(str(error))
    except Exception as error:  # Keep the interface usable while integration is in progress.
        st.error(f"Could not save the expense: {error}")
    else:
        if new_id is None:
            st.info("Duplicate expense skipped.")
        else:
            st.success("Expense saved successfully.")


def main() -> None:
    """Run the Smart Expense Tracker interface."""
    st.set_page_config(page_title="Smart Expense Tracker", page_icon="💸")
    st.title("Smart Expense Tracker")
    st.caption("A simple place to record, review, and understand your spending.")

    tab_add, tab_import, tab_analytics, tab_split = st.tabs(
        ["Add Expense", "Import", "Analytics", "Split"]
    )

    with tab_add:
        add_expense_form()
    with tab_import:
        st.subheader("Import a statement")
        st.info("CSV import will be connected on Day 2.")
    with tab_analytics:
        st.subheader("Understand your spending")
        st.info("Charts and budget predictions will be connected on Day 3.")
    with tab_split:
        st.subheader("Split shared expenses")
        st.info("Shared-expense balances will be connected on Day 3.")


if __name__ == "__main__":
    main()
