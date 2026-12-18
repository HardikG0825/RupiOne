"""RupiOne - Smart Expense Tracker (Streamlit app).

Run:  streamlit run app.py
"""

from datetime import date

import pandas as pd
import streamlit as st

import analytics
import db
import importer
import splitter

st.set_page_config(page_title="RupiOne", page_icon="💰", layout="wide")


@st.cache_resource
def setup_database():
    """Connect to the online database if one is set in secrets, then create the tables."""
    try:
        url = st.secrets["database"]["url"]
    except Exception:
        url = None
    db.configure(url)
    db.init_db()
    return db.storage_kind()


try:
    storage_kind = setup_database()
except Exception as exc:
    st.error("Could not connect to the database. Check the [database] url in "
             "your app secrets.")
    st.caption(f"Error type: {type(exc).__name__}")
    st.stop()

SAMPLE_CSV = """Date,Description,Debit,Credit
2025-03-01,Swiggy dinner,450,
2025-03-02,Uber to office,180,
2025-03-03,Salary credit,,50000
2025-03-04,Electricity bill,1600,
2025-03-05,BigBasket order,1250,
"""


def current_user():
    """Show the login / sign-up screen until someone is logged in.

    Returns (username, display_name). Accounts are stored in the database, so
    the same username and password work on any device.
    """
    account = st.session_state.get("account")
    if account:
        return account["username"], account["display_name"]

    st.title("💰 RupiOne")
    st.write("Track your spending, import bank statements and split shared "
             "costs. Log in, or create a free account to get your own private "
             "expense book that works on any device.")
    login_tab, signup_tab = st.tabs(["Log in", "Create account"])

    with login_tab:
        with st.form("login_form"):
            li_user = st.text_input("Username", key="li_user")
            li_pass = st.text_input("Password", type="password", key="li_pass")
            li_go = st.form_submit_button("Log in", type="primary")
        if li_go:
            try:
                found = db.authenticate(li_user, li_pass)
            except ValueError as exc:
                st.error(str(exc))
            else:
                if found is None:
                    st.error("Incorrect username or password.")
                else:
                    st.session_state["account"] = found
                    st.rerun()

    with signup_tab:
        with st.form("signup_form"):
            su_user = st.text_input("Choose a username", key="su_user",
                                    help="3-30 characters: letters, numbers, dot, dash, underscore")
            su_name = st.text_input("Your name (optional)", key="su_name")
            su_pass = st.text_input("Password (at least 8 characters)",
                                    type="password", key="su_pass")
            su_pass2 = st.text_input("Repeat password", type="password",
                                     key="su_pass2")
            su_go = st.form_submit_button("Create account", type="primary")
        if su_go:
            if su_pass != su_pass2:
                st.error("The two passwords do not match.")
            else:
                try:
                    name = db.create_user(su_user, su_pass, su_name)
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    st.session_state["account"] = db.authenticate(name, su_pass)
                    st.rerun()
        st.caption("There is no email reset, so remember your password. You can "
                   "change it later from the sidebar.")
    st.stop()


def logout():
    """Forget the logged-in person (their saved data stays in the database)."""
    st.session_state.clear()


def flash(message, kind="success"):
    """Show a message after the page reloads."""
    st.session_state["flash"] = (kind, message)
    st.rerun()


# --------------------------------------------------------------------------
# Load data and sidebar controls
# --------------------------------------------------------------------------
user, display_name = current_user()
all_df = db.get_expenses(user=user)
today = date.today()
this_month = today.strftime("%Y-%m")
months = sorted(set(all_df["date"].str[:7]) | {this_month}, reverse=True)
latest = all_df["date"].str[:7].max() if not all_df.empty else this_month
default_index = months.index(latest)

st.sidebar.title("💰 RupiOne")
st.sidebar.caption(f"Signed in as **{display_name}** (@{user})")
st.sidebar.button("Log out", on_click=logout)
with st.sidebar.expander("Change password"):
    with st.form("password_form", clear_on_submit=True):
        old_pw = st.text_input("Current password", type="password")
        new_pw = st.text_input("New password", type="password")
        change_go = st.form_submit_button("Change password")
    if change_go:
        try:
            db.change_password(user, old_pw, new_pw)
        except ValueError as exc:
            st.error(str(exc))
        else:
            st.success("Password changed.")
if storage_kind == "sqlite":
    st.sidebar.caption("Storage: local file (not permanent when hosted online)")
else:
    st.sidebar.caption("Storage: online database")
month_key = st.sidebar.selectbox("Month", months, index=default_index)
year, month = int(month_key[:4]), int(month_key[5:7])
budget = st.sidebar.number_input("Monthly budget (₹)", min_value=0.0,
                                 value=30000.0, step=1000.0)
limits = {}
with st.sidebar.expander("Category limits (optional)"):
    for cat in importer.CATEGORIES:
        value = st.number_input(f"{cat} limit (₹)", min_value=0.0, value=0.0,
                                step=500.0, key=f"limit_{cat}")
        if value > 0:
            limits[cat] = value

st.title("RupiOne - Smart Expense Tracker")

if "flash" in st.session_state:
    kind, text = st.session_state.pop("flash")
    getattr(st, kind)(text)

tab_dash, tab_add, tab_import, tab_shared, tab_export = st.tabs(
    ["📊 Dashboard", "➕ Add / Manage", "📥 Import CSV", "🤝 Shared", "📤 Export"])

# --------------------------------------------------------------------------
# Dashboard
# --------------------------------------------------------------------------
with tab_dash:
    report = analytics.month_report(all_df, year, month, budget,
                                    limits=limits or None)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Spent so far", f"₹{report['spent']:,.0f}")
    c2.metric("Projected month end", f"₹{report['projected']:,.0f}")
    c3.metric("Budget", f"₹{budget:,.0f}")
    c4.metric("Status", report["status"])

    if report["status"] == "Over budget":
        st.error("You have already gone over your budget this month.")
    elif report["status"] == "At risk":
        st.warning(f"At this pace you will overspend by about "
                   f"₹{report['overspend']:,.0f}.")
    elif report["status"] == "On track":
        st.success("You are on track to stay within budget.")

    for alert in report["category_alerts"]:
        st.warning(alert)

    summary = report["summary"]
    if summary.empty:
        st.info("No expenses in this month yet. Add one, import a CSV, "
                "or run `python seed_demo.py` for demo data.")
    else:
        left, right = st.columns(2)
        left.pyplot(analytics.pie_chart(summary))
        right.pyplot(analytics.bar_chart(summary))
        fig = analytics.projection_chart(all_df, year, month, budget)
        if fig is not None:
            st.pyplot(fig)
        st.subheader("Category totals")
        st.dataframe(summary.rename(columns={"category": "Category",
                                             "total": "Total (₹)"}),
                     hide_index=True)

# --------------------------------------------------------------------------
# Add / Manage
# --------------------------------------------------------------------------
with tab_add:
    st.subheader("Add an expense")
    with st.form("add_form", clear_on_submit=True):
        new_date = st.date_input("Date", value=today)
        new_amount = st.number_input("Amount (₹)", min_value=0.0, step=10.0)
        new_category = st.selectbox("Category", importer.CATEGORIES)
        new_desc = st.text_input("Description")
        submitted = st.form_submit_button("Add expense")
    if submitted:
        try:
            new_id = db.add_expense(new_date.isoformat(), new_amount,
                                    new_category, new_desc, user=user)
        except ValueError as exc:
            st.error(str(exc))
        else:
            if new_id is None:
                st.warning("This expense already exists (same date, amount "
                           "and description).")
            else:
                flash("Expense added.")

    st.divider()
    st.subheader(f"Edit or delete ({month_key})")
    month_df = db.get_expenses(month_key, user=user)
    if month_df.empty:
        st.info("Nothing to edit in this month.")
    else:
        st.dataframe(month_df, hide_index=True)
        labels = {
            r.id: f"#{r.id} | {r.date} | ₹{r.amount:,.2f} | {r.category} | {r.description}"
            for r in month_df.itertuples()
        }
        chosen = st.selectbox("Choose an expense", month_df["id"].tolist(),
                              format_func=lambda i: labels[i])
        row = month_df[month_df["id"] == chosen].iloc[0]
        categories = list(importer.CATEGORIES)
        if row["category"] not in categories:
            categories.append(row["category"])

        with st.form(f"edit_form_{chosen}"):
            e_date = st.date_input("Date", value=date.fromisoformat(row["date"]),
                                   key=f"e_date_{chosen}")
            e_amount = st.number_input("Amount (₹)", min_value=0.0,
                                       value=float(row["amount"]), step=10.0,
                                       key=f"e_amount_{chosen}")
            e_category = st.selectbox("Category", categories,
                                      index=categories.index(row["category"]),
                                      key=f"e_cat_{chosen}")
            e_desc = st.text_input("Description", value=row["description"],
                                   key=f"e_desc_{chosen}")
            col_a, col_b = st.columns(2)
            do_update = col_a.form_submit_button("Update")
            do_delete = col_b.form_submit_button("Delete")

        if do_update:
            try:
                changed = db.update_expense(int(chosen), user=user, date=e_date.isoformat(),
                                            amount=e_amount, category=e_category,
                                            description=e_desc)
            except ValueError as exc:
                st.error(str(exc))
            else:
                if changed:
                    flash("Expense updated.")
                else:
                    st.warning("Not updated. It may duplicate another expense.")
        if do_delete:
            if db.delete_expense(int(chosen), user=user):
                flash("Expense deleted.")

# --------------------------------------------------------------------------
# Import CSV
# --------------------------------------------------------------------------
with tab_import:
    st.subheader("Import a bank statement")
    st.write("Upload a CSV with a date, a description and either "
             "Debit/Credit columns or one Amount column. Credits (money "
             "received) are skipped, duplicates are ignored, and categories "
             "are guessed from the description.")
    st.download_button("Download a sample CSV", SAMPLE_CSV, "sample_bank.csv",
                       "text/csv")
    uploaded = st.file_uploader("Bank statement CSV", type="csv")
    if uploaded is not None and st.button("Import file"):
        st.session_state["import_result"] = importer.import_csv(uploaded, user=user)
        st.rerun()

    result = st.session_state.get("import_result")
    if result:
        m1, m2, m3 = st.columns(3)
        m1.metric("Added", result["added"])
        m2.metric("Duplicates skipped", result["duplicates"])
        m3.metric("Credits skipped", result["skipped_credits"])
        if result["errors"]:
            st.error(f"{len(result['errors'])} problem(s) found:")
            st.dataframe(pd.DataFrame({"Problem": result["errors"]}),
                         hide_index=True)
        elif result["added"]:
            st.success("Import finished.")

# --------------------------------------------------------------------------
# Shared expenses
# --------------------------------------------------------------------------
with tab_shared:
    st.subheader("Shared expenses (equal split)")
    shared_df = db.get_shared(user=user)

    if "participants" not in st.session_state:
        st.session_state["participants"] = (
            ", ".join(sorted(shared_df["paid_by"].unique()))
            if not shared_df.empty else "Hardik, Prityesh, Pratham, Hari")
    names_text = st.text_input("Participants (comma separated)",
                               key="participants")
    people = list(dict.fromkeys(p.strip() for p in names_text.split(",")
                                if p.strip()))

    if people:
        with st.form("shared_form", clear_on_submit=True):
            s_date = st.date_input("Date", value=today, key="s_date")
            s_desc = st.text_input("Description", key="s_desc")
            s_amount = st.number_input("Amount (₹)", min_value=0.0, step=10.0,
                                       key="s_amount")
            s_payer = st.selectbox("Paid by", people, key="s_payer")
            s_submit = st.form_submit_button("Add shared expense")
        if s_submit:
            try:
                new_id = db.add_shared(s_date.isoformat(), s_desc, s_amount,
                                       s_payer, user=user)
            except ValueError as exc:
                st.error(str(exc))
            else:
                if new_id is None:
                    st.warning("This shared expense already exists.")
                else:
                    flash("Shared expense added.")

    if shared_df.empty:
        st.info("No shared expenses yet.")
    else:
        st.dataframe(shared_df, hide_index=True)
        try:
            balances = splitter.compute_balances(shared_df.to_dict("records"),
                                                 people)
        except ValueError as exc:
            st.error(str(exc))
        else:
            st.subheader("Balances")
            st.dataframe(pd.DataFrame({
                "Person": list(balances),
                "Balance (₹)": list(balances.values()),
                "Status": ["is owed" if v > 0 else "owes" if v < 0 else "settled"
                           for v in balances.values()],
            }), hide_index=True)

            st.subheader("Who pays whom")
            transfers = splitter.settle(balances)
            if not transfers:
                st.success("Everyone is settled.")
            for payer, receiver, amount in transfers:
                st.write(f"**{payer}** pays **{receiver}** ₹{amount:,.2f}")

# --------------------------------------------------------------------------
# Export
# --------------------------------------------------------------------------
with tab_export:
    st.subheader("Export your data")
    if all_df.empty:
        st.info("No expenses to export yet.")
    else:
        st.download_button("Download all expenses (CSV)", db.export_csv(all_df),
                           "rupione_expenses.csv", "text/csv")
    shared_all = db.get_shared(user=user)
    if not shared_all.empty:
        st.download_button("Download shared expenses (CSV)",
                           db.export_csv(shared_all),
                           "rupione_shared.csv", "text/csv")

    st.divider()
    st.subheader("Danger zone")
    if st.button("Delete all my data"):
        st.session_state["confirm_clear"] = True
    if st.session_state.get("confirm_clear"):
        st.warning("This permanently deletes every expense and shared expense "
                   "in your account.")
        if st.button("Yes, delete everything"):
            db.clear_all(user=user)
            st.session_state["confirm_clear"] = False
            flash("All your data was deleted.")