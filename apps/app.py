"""RupiOne - Smart Expense Tracker (Streamlit Frontend).

Run:
    streamlit run apps/app.py
"""

import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

import analytics
import db
import importer
import seed_demo
import splitter


# ============================================================================
# PAGE CONFIG & THEME-SAFE STYLING
# ============================================================================

st.set_page_config(
    page_title="RupiOne — Smart Expense Tracker",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2rem;
        }
        div[data-testid="stMetric"] {
            background-color: rgba(128, 128, 128, 0.08);
            border: 1px solid rgba(128, 128, 128, 0.22);
            border-radius: 10px;
            padding: 0.85rem 1rem;
        }
        .rupione-banner {
            border-radius: 10px;
            padding: 0.9rem 1.1rem;
            border: 1px solid rgba(128, 128, 128, 0.25);
            background-color: rgba(128, 128, 128, 0.06);
            margin-bottom: 1rem;
        }
        .rupione-subtitle {
            opacity: 0.8;
            font-size: 0.95rem;
            margin-top: -0.4rem;
            margin-bottom: 1rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def setup_database():
    """Initialize SQLite schema and safe migrations once per app process."""
    db.init_db()
    return db.storage_kind()


try:
    storage_kind = setup_database()
except Exception as exc:
    st.error("Database initialization failed:")
    st.exception(exc)
    st.stop()


SAMPLE_CSV_FALLBACK = """Date,Description,Debit,Credit,Balance
01-01-2025,MONTHLY ALLOWANCE CREDIT,,15000,25000
02-01-2025,UPI-SWIGGY-9876,250,,24750
03-01-2025,UBER TRIP TO COLLEGE,180,,24570
04-01-2025,JIO PREPAID RECHARGE,499,,24071
05-01-2025,LOCAL CORNER KIOSK,120,,23951
02-01-2025,UPI-SWIGGY-9876,250,,23701
"""


# ============================================================================
# UI HELPERS
# ============================================================================

def format_inr(value):
    """Format a number in Indian Rupees (₹)."""
    if value < 0:
        return f"-₹{abs(value):,.2f}"
    return f"₹{value:,.2f}"


def flash(message, kind="success"):
    """Persist a one-time notification across st.rerun()."""
    st.session_state["flash"] = (kind, message)
    st.rerun()


def render_flash():
    """Display any pending flash message."""
    if "flash" in st.session_state:
        kind, text = st.session_state.pop("flash")
        getattr(st, kind)(text)


def render_chart(fig):
    """Render a Matplotlib figure and immediately release memory."""
    if fig is not None:
        st.pyplot(fig)
        plt.close(fig)


def render_budget_banner(report, budget):
    """Show budget status warning/success banners and category alerts."""
    spent = report["spent"]
    projected = report["projected"]
    if budget <= 0:
        st.info("Set a monthly budget above ₹0 in the sidebar to enable budget tracking.")
        return

    if spent > budget:
        over_now = spent - budget
        st.error(
            f"**Over Budget:** You have spent **₹{spent:,.0f}**, which is "
            f"**₹{over_now:,.0f}** above your ₹{budget:,.0f} budget."
        )
    elif report["status"] == "OVERSPEND":
        st.warning(
            f"**Budget Warning (At Risk):** At your current daily pace, "
            f"month-end spending is projected at **₹{projected:,.0f}** "
            f"(~**₹{report['overspend']:,.0f}** over budget)."
        )
    else:
        st.success(
            f"**On Track:** Projected month-end spending is **₹{projected:,.0f}**, "
            f"within your ₹{budget:,.0f} monthly budget."
        )

    for alert in report["category_alerts"]:
        st.warning(f"Category limit alert — {alert}")


def _sample_csv_bytes_and_path():
    sample_path = ROOT / "sample_data" / "statement.csv"
    if sample_path.exists():
        return sample_path.read_text(encoding="utf-8"), sample_path
    return SAMPLE_CSV_FALLBACK, None


def logout():
    """Clear session state on logout while keeping saved SQLite data intact."""
    st.session_state.clear()


# ============================================================================
# SCREEN 1: LOGIN / REGISTRATION
# ============================================================================

def screen_auth():
    st.title("💰 RupiOne — Smart Expense Tracker")
    st.markdown(
        '<p class="rupione-subtitle">'
        "Track where your money goes, forecast month-end spending, import bank CSVs, "
        "and settle roommate bills — all in Indian Rupees (₹)."
        "</p>",
        unsafe_allow_html=True,
    )

    col_left, col_right = st.columns([1.2, 1.0], gap="large")
    with col_left:
        login_tab, signup_tab = st.tabs(["Log In", "Create Account"])

        with login_tab:
            with st.form("login_form"):
                li_user = st.text_input("Username")
                li_pass = st.text_input("Password", type="password")
                li_go = st.form_submit_button("Log In", type="primary")

            if li_go:
                try:
                    found = db.authenticate(li_user, li_pass)
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    if found is None:
                        st.error("Incorrect username or password.")
                    else:
                        settings = db.get_user_settings(found["username"])
                        st.session_state["account"] = found
                        st.session_state["budget_value"] = settings["default_budget"]
                        st.rerun()

        with signup_tab:
            with st.form("signup_form"):
                su_user = st.text_input(
                    "Choose a username",
                    help="3-30 characters: letters, numbers, dot, dash, underscore ('local' is reserved)",
                )
                su_name = st.text_input("Display name (optional)")
                su_pass = st.text_input("Password (min 8 characters)", type="password")
                su_pass2 = st.text_input("Confirm password", type="password")
                su_go = st.form_submit_button("Create Account", type="primary")

            if su_go:
                if su_pass != su_pass2:
                    st.error("The two passwords do not match.")
                else:
                    try:
                        created = db.create_user(su_user, su_pass, su_name)
                    except ValueError as exc:
                        st.error(str(exc))
                    else:
                        acc = db.authenticate(created, su_pass)
                        settings = db.get_user_settings(created)
                        st.session_state["account"] = acc
                        st.session_state["budget_value"] = settings["default_budget"]
                        flash("Account created! Welcome to RupiOne.")

    with col_right:
        st.markdown('<div class="rupione-banner">', unsafe_allow_html=True)
        st.subheader("What RupiOne answers")
        st.markdown(
            "- **Where did my money go?** Category breakdowns & searchable expense logs.\n"
            "- **Will I overspend this month?** Live daily-pace month-end projection.\n"
            "- **Can I load my bank statement?** Auto-categorized CSV import with duplicate protection.\n"
            "- **Who owes whom in our room?** Equal bill splitting & fewest settlement transfers."
        )
        st.caption(
            "Your data is stored privately per account in local SQLite (`expenses.db`)."
        )
        st.markdown("</div>", unsafe_allow_html=True)


# ============================================================================
# SCREEN 2: MAIN DASHBOARD
# ============================================================================

def screen_dashboard(user, all_df, year, month, month_key, budget, limits):
    st.header("📊 Main Dashboard")
    st.caption(f"Overview for **{month_key}**")

    if all_df.empty:
        st.info(
            "No expenses recorded in your account yet. Add an expense, import a CSV, "
            "or load demo data to explore the dashboard."
        )
        if st.button("Load Demo Data", type="primary"):
            exp_cnt, sh_cnt = seed_demo.seed(user=user)
            flash(f"Loaded {exp_cnt} demo expenses and {sh_cnt} shared expenses.")
        return

    report = analytics.month_report(
        all_df, year, month, budget, limits=limits or None
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Monthly Spending", f"₹{report['spent']:,.0f}")
    c2.metric("Monthly Budget", f"₹{budget:,.0f}")
    rem = report["remaining"]
    c3.metric(
        "Remaining Budget",
        f"₹{rem:,.0f}" if rem >= 0 else f"-₹{abs(rem):,.0f}",
        delta="Available" if rem >= 0 else "Over limit",
        delta_color="normal" if rem >= 0 else "inverse",
    )
    c4.metric("Projected Month-End", f"₹{report['projected']:,.0f}")

    render_budget_banner(report, budget)

    summary = report["summary"]
    if summary.empty:
        st.info(f"No expenses logged in {month_key} yet.")
    else:
        left, right = st.columns(2)
        with left:
            render_chart(analytics.pie_chart(summary))
        with right:
            render_chart(analytics.bar_chart(summary))

    st.subheader("Monthly Spending Trends")
    trend_fig = analytics.trend_chart(all_df)
    if trend_fig is not None:
        render_chart(trend_fig)
    else:
        st.info("Not enough monthly history to plot spending trends.")

    st.subheader(f"Recent Transactions ({month_key})")
    month_df = db.get_expenses(month=month_key, user=user)
    if month_df.empty:
        st.info("No transactions in the selected month.")
    else:
        recent = month_df.head(8).copy()
        recent["Amount (₹)"] = recent["amount"].map(format_inr)
        st.dataframe(
            recent[["date", "category", "description", "source", "Amount (₹)"]].rename(
                columns={
                    "date": "Date",
                    "category": "Category",
                    "description": "Description",
                    "source": "Source",
                }
            ),
            hide_index=True,
        )


# ============================================================================
# SCREEN 3: ADD EXPENSE
# ============================================================================

def screen_add_expense(user, all_df):
    st.header("➕ Add Expense")
    st.caption("Record a new personal expense with validation and duplicate protection.")

    col_form, col_preview = st.columns([1.1, 1.0], gap="large")
    with col_form:
        with st.form("add_expense_form", clear_on_submit=True):
            exp_date = st.date_input("Date", value=date.today())
            exp_amount = st.number_input(
                "Amount (₹)", min_value=0.0, value=0.0, step=10.0, format="%.2f"
            )
            exp_category = st.selectbox("Category", importer.UI_CATEGORIES)
            exp_desc = st.text_input(
                "Description", placeholder="e.g., Swiggy lunch, Metro recharge"
            )
            submitted = st.form_submit_button("Add Expense", type="primary")

        if submitted:
            try:
                new_id = db.add_expense(
                    exp_date.isoformat(),
                    exp_amount,
                    exp_category,
                    exp_desc,
                    source="manual",
                    user=user,
                )
            except ValueError as exc:
                st.error(str(exc))
            else:
                if new_id is None:
                    st.warning(
                        "Duplicate skipped: an expense with the same date, amount, "
                        "and description already exists."
                    )
                else:
                    flash(f"Expense #{new_id} saved (₹{exp_amount:,.2f} — {exp_category}).")

    with col_preview:
        st.subheader("Latest 5 Expenses")
        if all_df.empty:
            st.info("No expenses added yet.")
        else:
            latest = all_df.head(5).copy()
            latest["Amount (₹)"] = latest["amount"].map(format_inr)
            st.dataframe(
                latest[["id", "date", "category", "description", "Amount (₹)"]].rename(
                    columns={
                        "id": "ID",
                        "date": "Date",
                        "category": "Category",
                        "description": "Description",
                    }
                ),
                hide_index=True,
            )


# ============================================================================
# SCREEN 4: MANAGE EXPENSES
# ============================================================================

def screen_manage_expenses(user, all_df):
    st.header("📝 Manage Expenses")
    st.caption("Filter, search, edit, or delete your saved expenses.")

    if all_df.empty:
        st.info("No expenses to manage yet. Add an expense or import a CSV first.")
        return

    f1, f2, f3 = st.columns(3)
    month_options = ["All Months"] + sorted(all_df["date"].str[:7].unique(), reverse=True)
    sel_month = f1.selectbox("Filter by Month", month_options)
    cat_options = ["All Categories"] + sorted(all_df["category"].unique())
    sel_cat = f2.selectbox("Filter by Category", cat_options)
    search_text = f3.text_input("Search Description", placeholder="Type keyword...")

    filtered = all_df.copy()
    if sel_month != "All Months":
        filtered = filtered[filtered["date"].str.startswith(sel_month)]
    if sel_cat != "All Categories":
        filtered = filtered[filtered["category"] == sel_cat]
    if search_text.strip():
        filtered = filtered[
            filtered["description"].str.contains(search_text.strip(), case=False, na=False)
        ]

    m1, m2 = st.columns(2)
    m1.metric("Matching Expenses", len(filtered))
    m2.metric(
        "Filtered Total",
        format_inr(float(filtered["amount"].sum())) if not filtered.empty else "₹0.00",
    )

    if filtered.empty:
        st.info("No expenses match the selected filters.")
        return

    table_df = filtered.copy()
    table_df["Amount (₹)"] = table_df["amount"].map(format_inr)
    st.dataframe(
        table_df[["id", "date", "category", "description", "source", "Amount (₹)"]].rename(
            columns={
                "id": "ID",
                "date": "Date",
                "category": "Category",
                "description": "Description",
                "source": "Source",
            }
        ),
        hide_index=True,
    )

    st.divider()
    st.subheader("Edit or Delete an Expense")
    labels = {
        r.id: f"#{r.id} | {r.date} | {format_inr(r.amount)} | {r.category} | {r.description}"
        for r in filtered.itertuples()
    }
    chosen_id = st.selectbox(
        "Select expense",
        filtered["id"].tolist(),
        format_func=lambda i: labels[i],
    )
    row = filtered[filtered["id"] == chosen_id].iloc[0]

    cat_list = list(importer.UI_CATEGORIES)
    if row["category"] not in cat_list:
        cat_list.append(row["category"])

    with st.form(f"edit_expense_form_{chosen_id}"):
        c1, c2 = st.columns(2)
        e_date = c1.date_input(
            "Date", value=date.fromisoformat(row["date"]), key=f"ed_{chosen_id}"
        )
        e_amt = c2.number_input(
            "Amount (₹)",
            min_value=0.0,
            value=float(row["amount"]),
            step=10.0,
            format="%.2f",
            key=f"ea_{chosen_id}",
        )
        c3, c4 = st.columns(2)
        e_cat = c3.selectbox(
            "Category",
            cat_list,
            index=cat_list.index(row["category"]),
            key=f"ec_{chosen_id}",
        )
        e_desc = c4.text_input(
            "Description", value=row["description"], key=f"edesc_{chosen_id}"
        )

        b1, b2 = st.columns(2)
        do_update = b1.form_submit_button("Save Changes", type="primary")
        do_delete = b2.form_submit_button("Delete Expense")

    if do_update:
        try:
            changed = db.update_expense(
                int(chosen_id),
                user=user,
                date=e_date.isoformat(),
                amount=e_amt,
                category=e_cat,
                description=e_desc,
            )
        except ValueError as exc:
            st.error(str(exc))
        else:
            if changed:
                flash(f"Expense #{chosen_id} updated.")
            else:
                st.warning(
                    "Not updated: it may duplicate another existing expense."
                )

    if do_delete:
        if db.delete_expense(int(chosen_id), user=user):
            flash(f"Expense #{chosen_id} deleted.")


# ============================================================================
# SCREEN 5: IMPORT BANK STATEMENT
# ============================================================================

def screen_import_csv(user):
    st.header("📥 Import Bank Statement")
    st.caption(
        "Upload a bank statement CSV with required columns `Date` (`DD-MM-YYYY`), "
        "`Description`, and `Debit` (optional `Credit`, `Balance`). Credits are "
        "skipped, categories are guessed automatically, and duplicates are ignored."
    )

    sample_text, sample_path = _sample_csv_bytes_and_path()
    c_dl, c_sample = st.columns(2)
    c_dl.download_button(
        "Download Sample Bank CSV",
        sample_text,
        file_name="statement.csv",
        mime="text/csv",
    )
    if sample_path is not None:
        if c_sample.button("Import Included sample_data/statement.csv"):
            with open(sample_path, "rb") as fh:
                st.session_state["import_result"] = importer.import_csv(fh, user=user)
            st.rerun()

    uploaded = st.file_uploader("Upload Bank Statement CSV", type=["csv"])
    if uploaded is not None and st.button("Import Uploaded CSV", type="primary"):
        st.session_state["import_result"] = importer.import_csv(uploaded, user=user)
        st.rerun()

    result = st.session_state.get("import_result")
    if result:
        st.divider()
        st.subheader("Import Summary")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Added", result["added"])
        m2.metric("Duplicates Skipped", result["duplicates"])
        m3.metric("Credits Skipped", result["skipped_credits"])
        m4.metric("Errors", len(result["errors"]))

        if result["errors"]:
            st.error(f"{len(result['errors'])} problem(s) found:")
            st.dataframe(
                pd.DataFrame({"Problem": result["errors"]}),
                hide_index=True,
            )
        if result["added"] > 0:
            st.success(f"Imported {result['added']} new expense(s) into SQLite.")
        elif not result["errors"]:
            st.info("No new expenses were added (all rows were duplicates or credits).")


# ============================================================================
# SCREEN 6: ANALYTICS AND REPORTS
# ============================================================================

def screen_analytics(all_df, year, month, month_key, budget):
    st.header("📈 Analytics & Reports")
    st.caption(f"Deep dive into **{month_key}** spending, projections, and category limits.")

    if all_df.empty:
        st.info("No expenses available for analytics yet. Add or import expenses first.")
        return

    saved_limits = st.session_state.setdefault("category_limits", {})
    with st.expander("Configure Optional Per-Category Limits (₹)"):
        limit_cols = st.columns(3)
        updated_limits = {}
        for idx, cat in enumerate(importer.UI_CATEGORIES):
            val = limit_cols[idx % 3].number_input(
                f"{cat} limit (₹)",
                min_value=0.0,
                value=float(saved_limits.get(cat, 0.0)),
                step=500.0,
                format="%.0f",
                key=f"limit_input_{cat}",
            )
            if val > 0:
                updated_limits[cat] = val
        st.session_state["category_limits"] = updated_limits

    active_limits = st.session_state["category_limits"]
    report = analytics.month_report(
        all_df, year, month, budget, limits=active_limits or None
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Spent so far", f"₹{report['spent']:,.0f}")
    c2.metric("Projected month-end", f"₹{report['projected']:,.0f}")
    c3.metric("Projected overspend", f"₹{report['overspend']:,.0f}")
    c4.metric("Day / Days in Month", f"{report['day']} / {report['days_in_month']}")

    render_budget_banner(report, budget)

    summary = report["summary"]
    if summary.empty:
        st.info(f"No expenses recorded for {month_key}.")
        return

    left, right = st.columns(2)
    with left:
        render_chart(analytics.pie_chart(summary))
    with right:
        render_chart(analytics.bar_chart(summary))

    proj_fig = analytics.projection_chart(all_df, year, month, budget)
    if proj_fig is not None:
        render_chart(proj_fig)

    st.subheader("Category Breakdown Report")
    total_spent = max(report["spent"], 1e-9)
    breakdown = summary.copy()
    breakdown["Share (%)"] = (breakdown["total"] / total_spent * 100).round(1)
    breakdown["Limit (₹)"] = breakdown["category"].map(
        lambda c: f"₹{active_limits[c]:,.0f}" if c in active_limits else "—"
    )
    breakdown["Status"] = breakdown.apply(
        lambda r: (
            "Over Limit"
            if r["category"] in active_limits and r["total"] > active_limits[r["category"]]
            else ("Within Limit" if r["category"] in active_limits else "No Limit")
        ),
        axis=1,
    )
    breakdown["Spent (₹)"] = breakdown["total"].map(format_inr)
    st.dataframe(
        breakdown[["category", "Spent (₹)", "Share (%)", "Limit (₹)", "Status"]].rename(
            columns={"category": "Category"}
        ),
        hide_index=True,
    )

    st.download_button(
        f"Download {month_key} Category Summary (CSV)",
        db.export_csv(summary),
        file_name=f"rupione_summary_{month_key}.csv",
        mime="text/csv",
    )


# ============================================================================
# SCREEN 7: SHARED EXPENSES / SPLIT BILLS
# ============================================================================

def screen_shared(user):
    st.header("🤝 Shared Expenses / Split Bills")
    st.caption("Split roommate costs equally and see the fewest payments needed to settle up.")

    shared_df = db.get_shared(user=user)
    if "participants_input" not in st.session_state:
        existing_payers = (
            sorted(shared_df["paid_by"].unique()) if not shared_df.empty else []
        )
        st.session_state["participants_input"] = (
            ", ".join(existing_payers)
            if existing_payers
            else "Hardik, Prityesh, Pratham, Hari"
        )

    names_text = st.text_input(
        "Participants (comma separated)", key="participants_input"
    )
    raw_names = [p.strip() for p in names_text.split(",") if p.strip()]
    people = list(dict.fromkeys(raw_names))
    if len(raw_names) != len(people):
        st.warning("Duplicate participant names were automatically ignored.")

    col_form, col_list = st.columns([1.0, 1.3], gap="large")
    with col_form:
        st.subheader("Add Shared Expense")
        if len(people) < 2:
            st.warning("Enter at least 2 participants above to add and split expenses.")
        else:
            with st.form("shared_expense_form", clear_on_submit=True):
                s_date = st.date_input("Date", value=date.today())
                s_desc = st.text_input(
                    "Description", placeholder="e.g., Groceries, Wi-Fi bill"
                )
                s_amt = st.number_input(
                    "Amount (₹)", min_value=0.0, value=0.0, step=50.0, format="%.2f"
                )
                s_payer = st.selectbox("Paid by", people)
                s_add = st.form_submit_button("Add Shared Expense", type="primary")

            if s_add:
                try:
                    new_id = db.add_shared(
                        s_date.isoformat(), s_desc, s_amt, s_payer, user=user
                    )
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    if new_id is None:
                        st.warning("This shared expense already exists.")
                    else:
                        flash("Shared expense added.")

    with col_list:
        st.subheader("Recorded Shared Expenses")
        if shared_df.empty:
            st.info("No shared expenses recorded yet.")
        else:
            disp = shared_df.copy()
            disp["Amount (₹)"] = disp["amount"].map(format_inr)
            st.dataframe(
                disp[["id", "date", "description", "paid_by", "Amount (₹)"]].rename(
                    columns={
                        "id": "ID",
                        "date": "Date",
                        "description": "Description",
                        "paid_by": "Paid By",
                    }
                ),
                hide_index=True,
            )

            del_labels = {
                r.id: f"#{r.id} | {r.date} | {r.paid_by} | {format_inr(r.amount)} | {r.description}"
                for r in shared_df.itertuples()
            }
            c_sel, c_btn = st.columns([3, 1])
            del_id = c_sel.selectbox(
                "Remove a shared expense",
                shared_df["id"].tolist(),
                format_func=lambda i: del_labels[i],
            )
            if c_btn.button("Delete"):
                if db.delete_shared(int(del_id), user=user):
                    flash(f"Shared expense #{del_id} removed.")

    if not shared_df.empty and len(people) >= 2:
        st.divider()
        entries = [
            (row["paid_by"], float(row["amount"]))
            for _, row in shared_df.iterrows()
        ]
        try:
            balances = splitter.compute_balances(entries, people)
        except ValueError as exc:
            st.error(str(exc))
        else:
            paid_totals = {p: 0.0 for p in people}
            for who, amt in entries:
                paid_totals[who] += amt
            equal_share = sum(paid_totals.values()) / len(people)
            transfers = splitter.settle(balances)

            st.metric("Equal Share per Person", format_inr(equal_share))
            b_left, b_right = st.columns(2, gap="large")
            with b_left:
                st.subheader("Net Balances")
                st.dataframe(
                    pd.DataFrame(
                        {
                            "Person": list(balances.keys()),
                            "Paid (₹)": [format_inr(paid_totals[p]) for p in balances],
                            "Balance (₹)": [format_inr(v) for v in balances.values()],
                            "Status": [
                                "Is owed"
                                if v > 0.005
                                else ("Owes" if v < -0.005 else "Settled")
                                for v in balances.values()
                            ],
                        }
                    ),
                    hide_index=True,
                )

            with b_right:
                st.subheader("Who Pays Whom")
                if not transfers:
                    st.success("Everyone is settled up!")
                else:
                    for payer, receiver, amount in transfers:
                        st.markdown(
                            f"- **{payer}** pays **{receiver}** **{format_inr(amount)}**"
                        )


# ============================================================================
# SCREEN 8: EXPORT DATA
# ============================================================================

def screen_export(user, all_df, month_key):
    st.header("📤 Export Data")
    st.caption("Download your saved personal expenses and shared bills as CSV files.")

    shared_df = db.get_shared(user=user)
    scope = st.radio(
        "Personal export scope",
        ["All recorded expenses", f"Selected month only ({month_key})"],
        horizontal=True,
    )
    export_df = (
        all_df
        if scope == "All recorded expenses"
        else db.get_expenses(month=month_key, user=user)
    )

    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.subheader("Personal Expenses")
        if export_df.empty:
            st.info("No personal expenses in this scope to export.")
        else:
            st.metric("Rows ready", len(export_df))
            suffix = "all" if scope == "All recorded expenses" else month_key
            st.download_button(
                "Download Personal Expenses (CSV)",
                db.export_csv(export_df),
                file_name=f"rupione_expenses_{suffix}.csv",
                mime="text/csv",
                type="primary",
            )

    with c2:
        st.subheader("Shared Roommate Expenses")
        if shared_df.empty:
            st.info("No shared expenses to export.")
        else:
            st.metric("Rows ready", len(shared_df))
            st.download_button(
                "Download Shared Expenses (CSV)",
                db.export_csv(shared_df),
                file_name="rupione_shared.csv",
                mime="text/csv",
            )


# ============================================================================
# SCREEN 9: USER SETTINGS
# ============================================================================

def screen_settings(user, display_name):
    st.header("⚙️ User Settings")
    st.caption("Manage your profile, budget preference, password, and saved data.")

    settings = db.get_user_settings(user)
    col_profile, col_pass = st.columns(2, gap="large")

    with col_profile:
        st.subheader("Profile & Budget Preference")
        with st.form("profile_form"):
            st.text_input("Username", value=f"@{user}", disabled=True)
            new_display = st.text_input("Display Name", value=display_name)
            new_def_budget = st.number_input(
                "Default Monthly Budget (₹)",
                min_value=0.0,
                value=float(settings["default_budget"]),
                step=500.0,
                format="%.0f",
            )
            save_prof = st.form_submit_button("Save Preferences", type="primary")

        if save_prof:
            try:
                db.update_user_settings(user, new_display, new_def_budget)
            except ValueError as exc:
                st.error(str(exc))
            else:
                updated = db.get_user_settings(user)
                st.session_state["account"]["display_name"] = updated["display_name"]
                st.session_state["budget_value"] = updated["default_budget"]
                flash("Profile preferences saved.")

    with col_pass:
        st.subheader("Change Password")
        with st.form("change_pw_form", clear_on_submit=True):
            old_pw = st.text_input("Current password", type="password")
            new_pw = st.text_input("New password (min 8 characters)", type="password")
            new_pw2 = st.text_input("Confirm new password", type="password")
            pw_submit = st.form_submit_button("Update Password")

        if pw_submit:
            if new_pw != new_pw2:
                st.error("New passwords do not match.")
            else:
                try:
                    db.change_password(user, old_pw, new_pw)
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    flash("Password changed successfully.")

    st.divider()
    st.subheader("Demo & Data Management")
    d1, d2 = st.columns(2)
    with d1:
        if st.button("Load Demo Data"):
            exp_cnt, sh_cnt = seed_demo.seed(user=user)
            if exp_cnt == 0 and sh_cnt == 0:
                flash("Demo data is already loaded (duplicates skipped).", kind="info")
            else:
                flash(f"Loaded {exp_cnt} demo expenses and {sh_cnt} shared expenses.")

    with d2:
        if st.button("Delete All My Data"):
            st.session_state["confirm_clear"] = True
        if st.session_state.get("confirm_clear"):
            st.warning(
                "This permanently deletes every expense and shared expense in your account."
            )
            y_col, n_col = st.columns(2)
            if y_col.button("Yes, Delete Everything", type="primary"):
                deleted = db.clear_all(user=user)
                st.session_state["confirm_clear"] = False
                st.session_state.pop("import_result", None)
                flash(
                    f"Deleted {deleted} expense(s) and all shared expenses.",
                    kind="info",
                )
            if n_col.button("Cancel"):
                st.session_state["confirm_clear"] = False
                st.rerun()


# ============================================================================
# MAIN APPLICATION ROUTER
# ============================================================================

def main():
    render_flash()

    account = st.session_state.get("account")
    if not account:
        screen_auth()
        return

    user = account["username"]
    display_name = account["display_name"]
    all_df = db.get_expenses(user=user)

    today = date.today()
    this_month = today.strftime("%Y-%m")
    months = (
        sorted(set(all_df["date"].str[:7]) | {this_month}, reverse=True)
        if not all_df.empty
        else [this_month]
    )
    latest_month = all_df["date"].str[:7].max() if not all_df.empty else this_month

    with st.sidebar:
        st.title("💰 RupiOne")
        st.caption(f"Signed in as **{display_name}** (@{user})")
        st.caption(
            "Storage: local SQLite (`expenses.db`)"
            if storage_kind == "sqlite"
            else f"Storage: {storage_kind}"
        )

        nav_options = [
            "📊 Main Dashboard",
            "➕ Add Expense",
            "📝 Manage Expenses",
            "📥 Import Bank Statement",
            "📈 Analytics & Reports",
            "🤝 Shared / Split Bills",
            "📤 Export Data",
            "⚙️ User Settings",
        ]
        page = st.radio("Navigation", nav_options, label_visibility="collapsed")

        st.divider()
        month_key = st.selectbox(
            "Active Month", months, index=months.index(latest_month)
        )
        year, month = int(month_key[:4]), int(month_key[5:7])

        default_budget = float(st.session_state.get("budget_value", 18000.0))
        budget = st.number_input(
            "Monthly Budget (₹)",
            min_value=0.0,
            value=default_budget,
            step=1000.0,
            format="%.0f",
            key="sidebar_budget",
        )
        st.session_state["budget_value"] = budget

        st.divider()
        st.button("Log Out", on_click=logout)

    limits = st.session_state.get("category_limits", {})

    if page == "📊 Main Dashboard":
        screen_dashboard(user, all_df, year, month, month_key, budget, limits)
    elif page == "➕ Add Expense":
        screen_add_expense(user, all_df)
    elif page == "📝 Manage Expenses":
        screen_manage_expenses(user, all_df)
    elif page == "📥 Import Bank Statement":
        screen_import_csv(user)
    elif page == "📈 Analytics & Reports":
        screen_analytics(all_df, year, month, month_key, budget)
    elif page == "🤝 Shared / Split Bills":
        screen_shared(user)
    elif page == "📤 Export Data":
        screen_export(user, all_df, month_key)
    elif page == "⚙️ User Settings":
        screen_settings(user, display_name)


if __name__ == "__main__":
    main()
