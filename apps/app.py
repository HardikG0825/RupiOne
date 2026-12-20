"""RupiOne - Smart Expense Tracker.  Run with:  streamlit run app.py

Everything the person sees lives in this one file: the welcome and login
screen, the sidebar, the top menu and the five pages (Dashboard, Transactions,
Import, Split, Account). It relies on db.py (storage and accounts),
importer.py (CSV import), analytics.py (budget numbers) and splitter.py
(shared costs).
"""

import calendar
import html
import re
import sys
from datetime import date
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import analytics
import db
import importer
import splitter

st.set_page_config(page_title="RupiOne", page_icon="💰", layout="wide")

# --------------------------------------------------------------------------
# Look and feel
# --------------------------------------------------------------------------
EMERALD, NAVY, GOLD, CORAL, SKY, SLATE = (
    "#10B981", "#0B1B3A", "#F5B83D", "#F43F5E", "#38BDF8", "#94A3B8")

CATEGORY_ICONS = {
    "Food": "🍔", "Groceries": "🛒", "Transport": "🚌", "Bills": "💡",
    "Rent": "🏠", "Shopping": "🛍️", "Entertainment": "🎬", "Health": "💊",
    "Education": "📚", "Other": "📦",
}
CATEGORY_COLORS = {
    "Food": "#FF8A5B", "Groceries": "#34D399", "Transport": "#38BDF8",
    "Bills": "#F5B83D", "Rent": "#6366F1", "Shopping": "#F472B6",
    "Entertainment": "#A78BFA", "Health": "#2DD4BF", "Education": "#60A5FA",
    "Other": "#94A3B8",
}
STATUS_STYLE = {
    "On track": "✅", "At risk": "⚠️", "Over budget": "🚨", "No budget set": "🎯",
}

CSS = """
<style>
.block-container, [data-testid="stMainBlockContainer"] {padding-top: 4rem; max-width: 1180px;}
footer, [data-testid="stAppDeployButton"] {visibility: hidden;}
.stApp {background-image: radial-gradient(900px 320px at 8% -8%, rgba(16,185,129,.12), transparent 70%), radial-gradient(800px 300px at 100% 0%, rgba(56,189,248,.12), transparent 70%); background-attachment: fixed;}
.stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {border-radius: 14px; font-weight: 600;}
[data-testid="stSidebar"] .stButton > button {width: 100%;}
button[data-testid^="stBaseButton-primary"] {background: linear-gradient(135deg, #10B981, #0EA5A4); border: none; color: #fff; box-shadow: 0 6px 16px rgba(16,185,129,.30);}
button[data-testid^="stBaseButton-primary"]:hover {filter: brightness(1.06); color: #fff;}
button[data-baseweb="tab"] {font-weight: 600;}
button[data-baseweb="tab"][aria-selected="true"] {color: #10B981;}
div[data-baseweb="tab-highlight"] {background-color: #10B981;}

.brand {font-size: 1.6rem; font-weight: 800; letter-spacing: -.02em; background: linear-gradient(90deg, #10B981, #38BDF8); -webkit-background-clip: text; background-clip: text; color: transparent; margin-bottom: 6px;}
.ph {margin: 4px 0 18px;}
.ph-title {font-size: 1.9rem; font-weight: 800; letter-spacing: -.02em; line-height: 1.2;}
.ph-sub {opacity: .7; margin-top: 8px;}

.wallet {position: relative; overflow: hidden; border-radius: 28px; padding: 28px 32px; color: #fff; background: linear-gradient(135deg, #0B1B3A 0%, #0F3D4C 58%, #10B981 135%); box-shadow: 0 18px 40px rgba(11,27,58,.28); display: flex; justify-content: space-between; align-items: center; gap: 24px; flex-wrap: wrap; margin-bottom: 16px;}
.wallet::before {content: ""; position: absolute; right: -70px; top: -80px; width: 240px; height: 240px; border-radius: 50%; background: rgba(255,255,255,.07);}
.wallet::after {content: ""; position: absolute; left: -50px; bottom: -90px; width: 200px; height: 200px; border-radius: 50%; background: rgba(255,255,255,.05);}
.wallet > div {position: relative; z-index: 1;}
.w-label {opacity: .75; font-size: .78rem; letter-spacing: .12em; text-transform: uppercase;}
.w-amount {font-size: 3rem; font-weight: 800; letter-spacing: -.02em; margin: 2px 0 6px;}
.w-row {display: flex; gap: 30px; flex-wrap: wrap; margin-top: 12px;}
.w-mini .k {opacity: .7; font-size: .74rem; text-transform: uppercase; letter-spacing: .08em;}
.w-mini .v {font-weight: 700; font-size: 1.15rem;}
.w-chip {display: inline-block; padding: 5px 14px; border-radius: 999px; background: rgba(255,255,255,.16); font-weight: 700; font-size: .82rem;}
.ring-wrap {position: relative; width: 132px; height: 132px;}
.ring {width: 100%; height: 100%; border-radius: 50%; background: conic-gradient(var(--c) calc(var(--p) * 1%), rgba(255,255,255,.18) 0); -webkit-mask: radial-gradient(farthest-side, transparent calc(100% - 13px), #000 calc(100% - 12px)); mask: radial-gradient(farthest-side, transparent calc(100% - 13px), #000 calc(100% - 12px));}
.ring-text {position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; line-height: 1.15;}
.ring-text b {font-size: 1.6rem;}
.ring-text small {opacity: .75; font-size: .7rem;}

.tiles {display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; margin: 0 0 18px;}
.tile {display: flex; align-items: center; gap: 14px; border-radius: 20px; padding: 16px 18px; background: rgba(127,140,160,.10); border: 1px solid rgba(127,140,160,.20);}
.t-ico {width: 46px; height: 46px; flex: none; border-radius: 15px; display: grid; place-items: center; font-size: 1.4rem; background: rgba(16,185,129,.16);}
.t-label {font-size: .72rem; text-transform: uppercase; letter-spacing: .08em; opacity: .65;}
.t-value {font-size: 1.3rem; font-weight: 800; line-height: 1.25;}
.t-sub {font-size: .78rem; opacity: .65;}

.cat-grid {display: grid; grid-template-columns: repeat(auto-fill, minmax(190px, 1fr)); gap: 12px; margin-bottom: 18px;}
.cat {border-radius: 18px; padding: 14px 16px; background: rgba(127,140,160,.08); border: 1px solid rgba(127,140,160,.18);}
.cat .c-top {display: flex; align-items: center; gap: 10px;}
.cat .c-ico {width: 38px; height: 38px; border-radius: 12px; display: grid; place-items: center; font-size: 1.2rem;}
.cat .c-name {font-weight: 700;}
.cat .c-amt {font-size: 1.25rem; font-weight: 800; margin: 8px 0 6px;}
.cat .track {height: 6px; border-radius: 99px; background: rgba(127,140,160,.22); overflow: hidden;}
.cat .fill {height: 100%; border-radius: 99px;}
.cat .c-pct {font-size: .74rem; opacity: .65; margin-top: 4px;}

.tx {display: flex; align-items: center; gap: 14px; padding: 11px 14px; margin: 8px 0; border-radius: 16px; background: rgba(127,140,160,.08); border: 1px solid rgba(127,140,160,.14);}
.tx .ico {width: 42px; height: 42px; flex: none; border-radius: 14px; display: grid; place-items: center; font-size: 1.25rem;}
.tx .mid {flex: 1; min-width: 0;}
.tx .t {font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;}
.tx .d {font-size: .78rem; opacity: .65;}
.tx .amt {font-weight: 800; color: #F43F5E; white-space: nowrap;}
.tx .badge {font-size: .65rem; padding: 1px 8px; border-radius: 99px; background: rgba(56,189,248,.18); color: #0EA5E9; margin-left: 6px; font-weight: 700;}

.tip {border-radius: 16px; padding: 12px 16px; margin: 8px 0; background: rgba(16,185,129,.08); border: 1px solid rgba(16,185,129,.25);}
.empty {text-align: center; padding: 38px 20px; border-radius: 24px; background: rgba(127,140,160,.08); border: 1px dashed rgba(127,140,160,.35); margin-bottom: 10px;}
.empty .e-ico {font-size: 3rem;}
.empty .e-title {font-size: 1.3rem; font-weight: 800; margin-top: 6px;}
.empty .e-sub {opacity: .7;}

.steps {display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; margin-bottom: 18px;}
.step {border-radius: 18px; padding: 14px 18px; background: rgba(16,185,129,.07); border: 1px solid rgba(16,185,129,.24);}
.step .s-num {display: inline-block; width: 28px; height: 28px; line-height: 28px; text-align: center; border-radius: 50%; background: #10B981; color: #fff; font-weight: 800; margin-right: 8px;}
.step .s-text {opacity: .75; font-size: .86rem; margin-top: 4px;}

.person {display: flex; align-items: center; gap: 12px; border-radius: 18px; padding: 12px 16px; margin: 8px 0; background: rgba(127,140,160,.08); border: 1px solid rgba(127,140,160,.18); border-left: 6px solid var(--c);}
.avatar {width: 40px; height: 40px; flex: none; line-height: 40px; text-align: center; border-radius: 50%; font-weight: 800; color: #fff; background: linear-gradient(135deg, #10B981, #38BDF8);}
.person .p-name {font-weight: 700; line-height: 1.2;}
.person .p-status {font-size: .78rem; opacity: .65;}
.person .p-amt {margin-left: auto; font-weight: 800; font-size: 1.1rem; color: var(--c);}
.settle {border-radius: 16px; padding: 13px 18px; margin: 8px 0; background: rgba(16,185,129,.09); border: 1px solid rgba(16,185,129,.28); font-size: 1.02rem;}
.settle .arrow {color: #10B981; font-weight: 800; margin: 0 6px;}
.settle .amt {float: right; font-weight: 800; color: #10B981;}

.user-chip {display: flex; align-items: center; gap: 12px; padding: 10px 12px; border-radius: 18px; background: rgba(16,185,129,.10); border: 1px solid rgba(16,185,129,.25); margin-bottom: 12px;}
.user-chip .u-name {font-weight: 700; line-height: 1.2;}
.user-chip .u-id {font-size: .78rem; opacity: .7;}

.land {border-radius: 30px; padding: 40px 38px; color: #fff; min-height: 470px; background: linear-gradient(145deg, #0B1B3A 0%, #0F3D4C 55%, #10B981 140%); box-shadow: 0 22px 50px rgba(11,27,58,.30);}
.land .l-badge {display: inline-block; padding: 6px 16px; border-radius: 999px; background: rgba(255,255,255,.14); font-weight: 800; letter-spacing: .02em;}
.land .l-title {font-size: 2.6rem; font-weight: 800; line-height: 1.1; letter-spacing: -.03em; margin: 20px 0 10px;}
.land .l-sub {opacity: .85; font-size: 1.05rem; max-width: 460px;}
.land ul {list-style: none; padding: 0; margin: 26px 0 0;}
.land li {margin: 12px 0; font-size: 1rem; opacity: .95;}
.land li span {display: inline-block; width: 34px; height: 34px; line-height: 34px; text-align: center; border-radius: 11px; background: rgba(255,255,255,.14); margin-right: 12px;}
</style>
"""

HIDE_SIDEBAR = """
<style>
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"] {display: none;}
</style>
"""


def show(markup):
    """Render a block of HTML."""
    st.markdown(markup, unsafe_allow_html=True)


def esc(text):
    """HTML-escape text. Always used for anything a person typed."""
    return html.escape(str(text))


def inr(amount, decimals=0):
    """Format a number as rupees with Indian grouping, e.g. ₹12,34,567."""
    amount = float(amount or 0)
    sign = "-" if amount < 0 else ""
    whole, dot, frac = f"{abs(amount):.{decimals}f}".partition(".")
    if len(whole) > 3:
        head = re.sub(r"(?<=\d)(?=(?:\d{2})+$)", ",", whole[:-3])
        whole = f"{head},{whole[-3:]}"
    return f"{sign}₹{whole}{dot}{frac}"


def cat_icon(category):
    """Emoji of a category."""
    return CATEGORY_ICONS.get(category, "📦")


def cat_label(category):
    """Category with its emoji, for example '🍔 Food'."""
    return f"{cat_icon(category)} {category}"


def cat_color(category):
    """Colour of a category."""
    return CATEGORY_COLORS.get(category, SLATE)


# --------------------------------------------------------------------------
# Small building blocks
# --------------------------------------------------------------------------
def page_header(title, subtitle=""):
    """Big page title with a soft subtitle."""
    show(f'<div class="ph"><div class="ph-title">{esc(title)}</div>'
         f'<div class="ph-sub">{esc(subtitle)}</div></div>')


def tiles(items):
    """Row of stat tiles. items = [(emoji, label, value, small_text), ...]."""
    parts = [f'<div class="tile"><div class="t-ico">{esc(icon)}</div><div>'
             f'<div class="t-label">{esc(label)}</div><div class="t-value">{esc(value)}</div>'
             f'<div class="t-sub">{esc(sub)}</div></div></div>'
             for icon, label, value, sub in items]
    show('<div class="tiles">' + "".join(parts) + "</div>")


def tip(icon, text):
    """Soft highlighted line of advice."""
    show(f'<div class="tip">{esc(icon)} &nbsp;{esc(text)}</div>')


def steps(items):
    """Numbered how-to cards. items = [(title, text), ...]."""
    parts = [f'<div class="step"><span class="s-num">{n}</span><b>{esc(title)}</b>'
             f'<div class="s-text">{esc(text)}</div></div>'
             for n, (title, text) in enumerate(items, start=1)]
    show('<div class="steps">' + "".join(parts) + "</div>")


def empty_state(icon, title, text):
    """Friendly box for pages with nothing to show yet."""
    show(f'<div class="empty"><div class="e-ico">{esc(icon)}</div>'
         f'<div class="e-title">{esc(title)}</div><div class="e-sub">{esc(text)}</div></div>')


def tx_feed(df, limit=60):
    """Show expenses as a feed of rounded rows with category emoji bubbles."""
    parts = []
    for row in df.head(limit).itertuples():
        color = cat_color(row.category)
        title = row.description if row.description else row.category
        badge = '<span class="badge">imported</span>' if row.source == "import" else ""
        parts.append(
            f'<div class="tx"><div class="ico" style="background:{color}26">'
            f'{esc(cat_icon(row.category))}</div><div class="mid">'
            f'<div class="t">{esc(title)}{badge}</div>'
            f'<div class="d">{esc(row.date)} · {esc(row.category)}</div></div>'
            f'<div class="amt">-{inr(row.amount, 2)}</div></div>')
    show("".join(parts))


def person_cards(balances):
    """One card per person with their balance."""
    parts = []
    for name, value in balances.items():
        color = EMERALD if value > 0 else CORAL if value < 0 else SLATE
        status = "is owed" if value > 0 else "owes" if value < 0 else "all settled"
        parts.append(
            f'<div class="person" style="--c:{color}"><div class="avatar" '
            f'style="background:{color}">{esc(name[:1].upper())}</div><div>'
            f'<div class="p-name">{esc(name)}</div><div class="p-status">{status}</div>'
            f'</div><div class="p-amt">{inr(abs(value), 2)}</div></div>')
    show("".join(parts))


def flash(message, kind="success"):
    """Show a message after the page reloads."""
    st.session_state["flash"] = (kind, message)
    st.rerun()


def show_flash():
    """Display and clear a pending flash message."""
    if "flash" in st.session_state:
        kind, text = st.session_state.pop("flash")
        getattr(st, kind)(text)


def insights(report, month_df):
    """Return a few (emoji, sentence) insights about the month."""
    items = []
    summary = report["summary"]
    top = summary.iloc[0] if not summary.empty else None
    if top is not None and report["spent"] > 0:
        share = top["total"] / report["spent"] * 100
        items.append(("🏆", f"Top category: {cat_label(top['category'])} at "
                            f"{inr(top['total'])} ({share:.0f}% of your spending)."))
    if not month_df.empty:
        big = month_df.loc[month_df["amount"].idxmax()]
        what = f" on {big['description']}" if big["description"] else ""
        items.append(("💸", f"Biggest expense: {inr(big['amount'])}{what} ({big['date']})."))

    budget = report["budget"]
    if budget <= 0:
        items.append(("🎯", "Set a monthly budget in the sidebar to unlock budget tips."))
    elif report["status"] in ("Over budget", "At risk") and top is not None:
        scale = report["days_in_month"] / max(report["day"], 1)
        saving = 0.15 * top["total"] * scale
        items.append(("💡", f"At this pace you may overspend by {inr(report['overspend'])}. "
                            f"Trimming {top['category']} by 15% would save about {inr(saving)}."))
    else:
        items.append(("✅", f"You are on track and could still save about "
                            f"{inr(max(budget - report['projected'], 0))} this month."))
    return items


def month_progress(year, month):
    """Return (day, days_in_month): today's day for the current month, else the full month."""
    days = calendar.monthrange(year, month)[1]
    today = date.today()
    return (today.day if (today.year, today.month) == (year, month) else days), days


# --------------------------------------------------------------------------
# Charts (Altair, so they follow the light or dark theme)
# --------------------------------------------------------------------------
def donut_chart(summary):
    """Donut chart of spending by category."""
    colors = [cat_color(c) for c in summary["category"]]
    return (alt.Chart(summary)
            .mark_arc(innerRadius=68, outerRadius=112, cornerRadius=6, padAngle=0.02)
            .encode(
                theta=alt.Theta("total:Q"),
                color=alt.Color("category:N", legend=alt.Legend(title=None, orient="right"),
                                scale=alt.Scale(domain=list(summary["category"]), range=colors)),
                tooltip=[alt.Tooltip("category:N", title="Category"),
                         alt.Tooltip("total:Q", title="Spent (₹)", format=",.0f")])
            .properties(height=270))


def projection_chart(month_df, report):
    """Area chart of cumulative spending with the projection and the budget line."""
    day, days = report["day"], report["days_in_month"]
    daily = (month_df.assign(day=month_df["date"].str[8:10].astype(int))
             .groupby("day")["amount"].sum()
             .reindex(range(1, day + 1), fill_value=0).cumsum())
    actual = pd.DataFrame({"day": daily.index, "spent": daily.values})
    x = alt.X("day:Q", scale=alt.Scale(domain=[1, days], nice=False), title="Day of month")
    y = alt.Y("spent:Q", scale=alt.Scale(zero=True), title=None)
    base = alt.Chart(actual).encode(x=x, y=y)
    layers = [base.mark_area(color=EMERALD, opacity=0.18),
              base.mark_line(color=EMERALD, strokeWidth=3,
                          point=alt.OverlayMarkDef(color=EMERALD, size=45))]
    if day < days:
        proj = pd.DataFrame({"day": [day, days],
                             "spent": [report["spent"], report["projected"]]})
        layers.append(alt.Chart(proj).mark_line(color=GOLD, strokeWidth=2.5,
                                                strokeDash=[7, 5]).encode(x=x, y=y))
    if report["budget"] > 0:
        rule = pd.DataFrame({"budget": [report["budget"]]})
        layers.append(alt.Chart(rule).mark_rule(color=CORAL, strokeWidth=2,
                                                strokeDash=[2, 4]).encode(y="budget:Q"))
    return alt.layer(*layers).properties(height=270)


# --------------------------------------------------------------------------
# Database and login
# --------------------------------------------------------------------------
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


def logout():
    """Forget the logged-in person (their saved data stays in the database)."""
    st.session_state.clear()


def landing_page():
    """Welcome screen with the login and sign-up forms. Stops the script at the end."""
    show(CSS + HIDE_SIDEBAR)
    left, right = st.columns([1.1, 1], gap="large")

    with left:
        show('<div class="land"><span class="l-badge">💰 RupiOne</span>'
             '<div class="l-title">Know where every rupee goes.</div>'
             '<div class="l-sub">Track spending, import bank statements, split bills '
             'with friends and plan your month, all in one place.</div><ul>'
             '<li><span>📊</span>A dashboard that shows where the month is heading</li>'
             '<li><span>📥</span>Bank CSV import that sorts expenses for you</li>'
             '<li><span>🤝</span>Fair splits with the fewest payments</li>'
             '<li><span>🔒</span>Your own private account on any device</li></ul></div>')

    with right, st.container(border=True):
        login_tab, signup_tab = st.tabs(["Log in", "Create account"])

        with login_tab:
            st.markdown("#### Welcome back")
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
            st.markdown("#### Create your free account")
            with st.form("signup_form"):
                su_user = st.text_input(
                    "Choose a username", key="su_user",
                    help="3-30 characters: letters, numbers, dot, dash, underscore")
                su_name = st.text_input("Your name (optional)", key="su_name")
                su_pass = st.text_input("Password (at least 8 characters)",
                                        type="password", key="su_pass")
                su_pass2 = st.text_input("Repeat password", type="password", key="su_pass2")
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
            st.caption("There is no email reset, so remember your password. "
                       "You can change it later on the Account page.")
    st.stop()


# --------------------------------------------------------------------------
# Not logged in: show the welcome screen
# --------------------------------------------------------------------------
account = st.session_state.get("account")
if not account:
    landing_page()

# --------------------------------------------------------------------------
# Logged in: sidebar settings shared by all pages
# --------------------------------------------------------------------------
show(CSS)
user, display_name = account["username"], account["display_name"]

st.sidebar.markdown('<div class="brand">💰 RupiOne</div>', unsafe_allow_html=True)
st.sidebar.markdown(
    f'<div class="user-chip"><div class="avatar">{esc((display_name or user)[:1].upper())}</div>'
    f'<div><div class="u-name">{esc(display_name)}</div><div class="u-id">@{esc(user)}</div>'
    f'</div></div>', unsafe_allow_html=True)

_all_df = db.get_expenses(user=user)
_this_month = date.today().strftime("%Y-%m")
_months = sorted(set(_all_df["date"].str[:7]) | {_this_month}, reverse=True)
if st.session_state.get("month_key") not in _months:
    st.session_state["month_key"] = (_all_df["date"].str[:7].max()
                                     if not _all_df.empty else _this_month)

st.sidebar.selectbox("📅 Month", _months, key="month_key")
st.sidebar.number_input("💰 Monthly budget (₹)", min_value=0.0, value=30000.0,
                        step=1000.0, key="budget")
_limits = {}
with st.sidebar.expander("🚦 Category limits (optional)"):
    for _cat in importer.CATEGORIES:
        _value = st.number_input(f"{cat_label(_cat)} limit (₹)", min_value=0.0,
                                 value=0.0, step=500.0, key=f"limit_{_cat}")
        if _value > 0:
            _limits[_cat] = _value
st.sidebar.button("Log out", on_click=logout)
st.sidebar.caption("☁️ Storage: online database" if storage_kind == "online"
                   else "💾 Storage: local file (not permanent when hosted online)")

month_key = st.session_state["month_key"]
CTX = {
    "user": user,
    "name": display_name,
    "month_key": month_key,
    "year": int(month_key[:4]),
    "month": int(month_key[5:7]),
    "budget": st.session_state["budget"],
    "limits": _limits,
}


# --------------------------------------------------------------------------
# Page 1: Dashboard
# --------------------------------------------------------------------------
def dashboard_page():
    """Month at a glance: wallet card, stats, categories, charts and recent activity."""
    c = CTX
    show_flash()
    all_df = db.get_expenses(user=c["user"])
    day, days = month_progress(c["year"], c["month"])
    report = analytics.month_report(all_df, c["year"], c["month"], c["budget"],
                                    as_of_day=day, limits=c["limits"] or None)
    report = {**report, "day": day, "days_in_month": days, "budget": c["budget"]}
    month_all = all_df[all_df["date"].str.startswith(c["month_key"])]
    month_df = month_all[month_all["date"].str[8:10].astype(int) <= day]
    month_label = f"{calendar.month_name[c['month']]} {c['year']}"

    page_header(f"Welcome back, {c['name']} 👋", "Here is how your money is doing.")

    if month_df.empty:
        if month_all.empty:
            empty_state("🌱", f"Nothing in {month_label} yet",
                        "Add your first expense or import a bank statement to bring "
                        "this dashboard to life. Pick another month in the sidebar "
                        "if your data is elsewhere.")
        else:
            empty_state("📅", "Nothing spent up to today",
                        f"All {len(month_all)} expense(s) in {month_label} are dated "
                        "after today. They will count once their date arrives.")
        col1, col2, _ = st.columns([1, 1, 2])
        col1.page_link(PAGES["transactions"], label="Add an expense", icon="➕")
        col2.page_link(PAGES["import"], label="Import a CSV", icon="📥")
        st.stop()

    spent, budget = report["spent"], report["budget"]
    status_emoji = STATUS_STYLE[report["status"]]
    if budget > 0:
        used = spent / budget * 100
        ring_color = "#34D399" if used < 75 else "#FBBF24" if used < 100 else "#FB7185"
        ring = (f'<div class="ring-wrap"><div class="ring" style="--p:{min(used, 100):.0f};'
                f'--c:{ring_color}"></div><div class="ring-text"><b>{used:.0f}%</b>'
                f'<small>of budget</small></div></div>')
    else:
        ring = ('<div class="ring-wrap"><div class="ring-text"><b>🎯</b>'
                '<small>set a budget<br>in the sidebar</small></div></div>')

    left_text = inr(budget - spent) if budget > 0 else "-"
    show(
        f'<div class="wallet"><div><div class="w-label">Spent in {esc(month_label)}</div>'
        f'<div class="w-amount">{inr(spent)}</div>'
        f'<span class="w-chip">{status_emoji} {esc(report["status"])}</span>'
        f'<div class="w-row">'
        f'<div class="w-mini"><div class="k">Budget</div><div class="v">{inr(budget)}</div></div>'
        f'<div class="w-mini"><div class="k">Left</div><div class="v">{left_text}</div></div>'
        f'<div class="w-mini"><div class="k">Projected</div><div class="v">'
        f'{inr(report["projected"])}</div></div></div></div>{ring}</div>')

    summary = report["summary"]
    biggest = month_df.loc[month_df["amount"].idxmax()]
    tiles([
        ("📆", "Daily average", inr(spent / max(report["day"], 1)),
         f"over {report['day']} days"),
        ("🧾", "Transactions", str(len(month_df)), "this month"),
        ("🏆", "Top category", cat_label(summary.iloc[0]["category"]),
         inr(summary.iloc[0]["total"])),
        ("💸", "Biggest expense", inr(biggest["amount"]),
         (biggest["description"] or biggest["category"])[:28]),
    ])
    for alert in report["category_alerts"]:
        st.warning("🚦 " + alert)

    st.markdown("#### ✨ Insights")
    for icon, text in insights(report, month_df):
        tip(icon, text)

    st.markdown("#### 🗂️ Categories")
    parts = []
    for row in summary.itertuples():
        color, share = cat_color(row.category), row.total / spent * 100
        parts.append(
            f'<div class="cat"><div class="c-top"><div class="c-ico" '
            f'style="background:{color}26">{esc(cat_icon(row.category))}</div>'
            f'<div class="c-name">{esc(row.category)}</div></div>'
            f'<div class="c-amt">{inr(row.total)}</div>'
            f'<div class="track"><div class="fill" style="width:{share:.0f}%;'
            f'background:{color}"></div></div><div class="c-pct">{share:.0f}% of spending</div></div>')
    show('<div class="cat-grid">' + "".join(parts) + "</div>")

    st.markdown("#### 📈 Charts")
    col1, col2 = st.columns(2)
    with col1, st.container(border=True):
        st.markdown("**Spending by category**")
        st.altair_chart(donut_chart(summary))
    with col2, st.container(border=True):
        st.markdown("**Spending vs budget**")
        st.altair_chart(projection_chart(month_df, report))
        st.caption("🟢 spent so far   🟡 projected   🔴 budget")

    trend = (all_df.assign(month=all_df["date"].str[:7])
             .groupby("month")["amount"].sum().sort_index().tail(6))
    if len(trend) > 1:
        with st.container(border=True):
            st.markdown("**Month by month**")
            st.bar_chart(trend, color=EMERALD, height=220)

    st.markdown("#### 🕒 Recent activity")
    tx_feed(month_df, limit=6)


# --------------------------------------------------------------------------
# Page 2: Transactions
# --------------------------------------------------------------------------
def transactions_page():
    """Add, search, edit and delete expenses."""
    c = CTX
    user = c["user"]
    show_flash()
    page_header("🧾 Transactions", "Add what you spend, fix mistakes and search your history.")

    left, right = st.columns([1, 1.8], gap="large")

    with left, st.container(border=True):
        st.markdown("#### ➕ New expense")
        with st.form("add_form", clear_on_submit=True):
            new_date = st.date_input("Date", value=date.today())
            new_amount = st.number_input("Amount (₹)", min_value=0.0, step=10.0, format="%.2f")
            new_category = st.selectbox("Category", importer.CATEGORIES, format_func=cat_label)
            new_desc = st.text_input("Description", placeholder="e.g. Lunch with friends")
            submitted = st.form_submit_button("Add expense", type="primary")
        if submitted:
            try:
                new_id = db.add_expense(new_date.isoformat(), new_amount, new_category,
                                        new_desc, user=user)
            except ValueError as exc:
                st.error(str(exc))
            else:
                if new_id is None:
                    st.warning("This expense already exists (same date, amount and description).")
                else:
                    flash("Expense added. 🎉")

    with right:
        month_df = db.get_expenses(c["month_key"], user=user)
        st.markdown(f"#### 📚 {c['month_key']} history")
        query = st.text_input("🔎 Search", placeholder="Search by description or category",
                              label_visibility="collapsed")
        shown = month_df
        if query.strip():
            q = query.strip()
            hit = (month_df["description"].str.contains(q, case=False, regex=False)
                   | month_df["category"].str.contains(q, case=False, regex=False))
            shown = month_df[hit]

        if month_df.empty:
            empty_state("🧾", "No expenses in this month", "Add one using the form on the left.")
            return
        if shown.empty:
            empty_state("🔎", "No matches", "Try a different search word.")
            return

        st.caption(f"{len(shown)} transaction(s) · total {inr(shown['amount'].sum(), 2)}"
                   + (" · showing the latest 60" if len(shown) > 60 else ""))
        tx_feed(shown, limit=60)

        with st.expander("✏️ Edit or delete an expense"):
            labels = {r.id: f"{r.date} | {inr(r.amount, 2)} | {r.category} | {r.description}"
                      for r in shown.itertuples()}
            chosen = st.selectbox("Choose an expense", shown["id"].tolist(),
                                  format_func=lambda i: labels[i])
            row = shown[shown["id"] == chosen].iloc[0]
            categories = list(importer.CATEGORIES)
            if row["category"] not in categories:
                categories.append(row["category"])

            with st.form(f"edit_form_{chosen}"):
                e_date = st.date_input("Date", value=date.fromisoformat(row["date"]),
                                       key=f"e_date_{chosen}")
                e_amount = st.number_input("Amount (₹)", min_value=0.0,
                                           value=float(row["amount"]), step=10.0,
                                           format="%.2f", key=f"e_amount_{chosen}")
                e_category = st.selectbox("Category", categories,
                                          index=categories.index(row["category"]),
                                          format_func=cat_label, key=f"e_cat_{chosen}")
                e_desc = st.text_input("Description", value=row["description"],
                                       key=f"e_desc_{chosen}")
                col_a, col_b = st.columns(2)
                do_update = col_a.form_submit_button("Update", type="primary")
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
                        flash("Expense updated. ✅")
                    else:
                        st.warning("Not updated. It may duplicate another expense.")
            if do_delete and db.delete_expense(int(chosen), user=user):
                flash("Expense deleted. 🗑️")


# --------------------------------------------------------------------------
# Page 3: Import
# --------------------------------------------------------------------------
SAMPLE_CSV = """Date,Description,Debit,Credit
2025-03-01,Swiggy dinner,450,
2025-03-02,Uber to office,180,
2025-03-03,Salary credit,,50000
2025-03-04,Electricity bill,1600,
2025-03-05,BigBasket order,1250,
"""


def import_page():
    """Import a bank statement CSV."""
    user = CTX["user"]
    page_header("📥 Import a bank statement",
                "Upload a CSV and RupiOne files every expense under the right category.")
    steps([
        ("Get your CSV", "Download a statement from your bank, or try our sample."),
        ("Upload it", "It needs a date, a description and a debit or amount column."),
        ("Import", "Credits and duplicates are skipped automatically."),
    ])

    left, right = st.columns([1.3, 1], gap="large")
    with left, st.container(border=True):
        uploaded = st.file_uploader("Drop your bank statement here", type="csv")
        if uploaded is not None and st.button("Import file", type="primary"):
            with st.spinner("Reading your statement..."):
                st.session_state["import_result"] = importer.import_csv(uploaded, user=user)
            st.rerun()
    with right, st.container(border=True):
        st.markdown("**Not sure about the format?**")
        st.caption("Debit/Credit columns or a single Amount column both work. "
                   "Dates like 15/03/2025 are read day first.")
        st.download_button("⬇️ Download sample CSV", SAMPLE_CSV, "sample_bank.csv", "text/csv")

    result = st.session_state.get("import_result")
    if result:
        st.markdown("#### Result")
        tiles([
            ("✅", "Added", str(result["added"]), "new expenses"),
            ("♻️", "Duplicates skipped", str(result["duplicates"]), "already saved"),
            ("💵", "Credits skipped", str(result["skipped_credits"]), "money received"),
        ])
        if result["errors"]:
            st.error(f"{len(result['errors'])} row(s) had problems:")
            st.dataframe(pd.DataFrame({"Problem": result["errors"]}), hide_index=True)
        elif result["added"]:
            st.success("Import finished. Open the Dashboard to see your spending. 🎉")
            st.page_link(PAGES["dashboard"], label="Go to Dashboard", icon="📊")


# --------------------------------------------------------------------------
# Page 4: Split
# --------------------------------------------------------------------------
def split_page():
    """Shared expenses, balances and who pays whom."""
    user = CTX["user"]
    show_flash()
    page_header("🤝 Split with friends", "Record shared bills and see who should pay whom.")

    shared_df = db.get_shared(user=user)
    if "participants" not in st.session_state:
        st.session_state["participants"] = (
            ", ".join(sorted(shared_df["paid_by"].unique())) if not shared_df.empty else "")

    left, right = st.columns([1, 1.6], gap="large")

    with left, st.container(border=True):
        st.markdown("#### 👥 Who is sharing?")
        names_text = st.text_input("Names, separated by commas",
                                   placeholder="Asha, Ravi, Meera", key="participants")
        people = list(dict.fromkeys(p.strip() for p in names_text.split(",") if p.strip()))

        st.markdown("#### 🧾 Add a shared expense")
        if not people:
            st.info("Type the names above first.")
        else:
            with st.form("shared_form", clear_on_submit=True):
                s_date = st.date_input("Date", value=date.today(), key="s_date")
                s_desc = st.text_input("Description", key="s_desc", placeholder="e.g. Groceries")
                s_amount = st.number_input("Amount (₹)", min_value=0.0, step=10.0,
                                           format="%.2f", key="s_amount")
                s_payer = st.selectbox("Paid by", people, key="s_payer")
                s_submit = st.form_submit_button("Add shared expense", type="primary")
            if s_submit:
                try:
                    new_id = db.add_shared(s_date.isoformat(), s_desc, s_amount, s_payer,
                                           user=user)
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    if new_id is None:
                        st.warning("This shared expense already exists.")
                    else:
                        flash("Shared expense added. 🤝")

    with right:
        if shared_df.empty:
            empty_state("🤝", "No shared expenses yet",
                        "Add the first one on the left and balances will appear here.")
            return
        try:
            entries = shared_df[["paid_by", "amount"]].itertuples(index=False, name=None)
            balances = splitter.compute_balances(entries, people)
        except ValueError as exc:
            st.error(str(exc))
            return

        st.markdown("#### ⚖️ Balances")
        person_cards(balances)

        st.markdown("#### 💸 Who pays whom")
        transfers = splitter.settle(balances)
        if not transfers:
            st.success("Everyone is settled. 🎉")
        for payer, receiver, amount in transfers:
            show(f'<div class="settle"><b>{esc(payer)}</b><span class="arrow">→</span>'
                 f'<b>{esc(receiver)}</b><span class="amt">{inr(amount, 2)}</span></div>')

        with st.expander("📋 All shared expenses"):
            st.dataframe(shared_df, hide_index=True, column_config={
                "amount": st.column_config.NumberColumn("amount", format="₹%.2f")})


# --------------------------------------------------------------------------
# Page 5: Account
# --------------------------------------------------------------------------
def account_page():
    """Profile, password, export and delete-all."""
    c = CTX
    user = c["user"]
    show_flash()
    page_header("⚙️ Your account", "Manage your profile, export your data and stay secure.")

    col1, col2 = st.columns(2, gap="large")

    with col1, st.container(border=True):
        show(f'<div class="user-chip"><div class="avatar">{esc((c["name"] or user)[:1].upper())}'
             f'</div><div><div class="u-name">{esc(c["name"])}</div>'
             f'<div class="u-id">@{esc(user)}</div></div></div>')
        st.caption("Log in with this username on any device to see your data.")

        st.markdown("#### 🔑 Change password")
        with st.form("password_form", clear_on_submit=True):
            old_pw = st.text_input("Current password", type="password")
            new_pw = st.text_input("New password (at least 8 characters)", type="password")
            change_go = st.form_submit_button("Change password", type="primary")
        if change_go:
            try:
                db.change_password(user, old_pw, new_pw)
            except ValueError as exc:
                st.error(str(exc))
            else:
                st.success("Password changed. 🔒")

    with col2:
        with st.container(border=True):
            st.markdown("#### 📤 Export your data")
            expenses_df = db.get_expenses(user=user)
            shared_df = db.get_shared(user=user)
            if expenses_df.empty and shared_df.empty:
                st.info("Nothing to export yet.")
            if not expenses_df.empty:
                st.download_button(f"⬇️ Expenses ({len(expenses_df)} rows)",
                                   db.export_csv(expenses_df), "rupione_expenses.csv", "text/csv")
            if not shared_df.empty:
                st.download_button(f"⬇️ Shared expenses ({len(shared_df)} rows)",
                                   db.export_csv(shared_df), "rupione_shared.csv", "text/csv")

        with st.container(border=True):
            st.markdown("#### 🧨 Danger zone")
            st.caption("Deletes every expense and shared expense in your account. "
                       "Your login stays.")
            if st.button("Delete all my data"):
                st.session_state["confirm_clear"] = True
            if st.session_state.get("confirm_clear"):
                st.warning("This cannot be undone.")
                if st.button("Yes, delete everything", type="primary"):
                    db.clear_all(user=user)
                    st.session_state["confirm_clear"] = False
                    flash("All your data was deleted.")


# --------------------------------------------------------------------------
# Menu (top bar) and run the chosen page
# --------------------------------------------------------------------------
PAGES = {
    "dashboard": st.Page(dashboard_page, title="Dashboard", icon="📊",
                         url_path="dashboard", default=True),
    "transactions": st.Page(transactions_page, title="Transactions", icon="🧾",
                            url_path="transactions"),
    "import": st.Page(import_page, title="Import", icon="📥", url_path="import"),
    "split": st.Page(split_page, title="Split", icon="🤝", url_path="split"),
    "account": st.Page(account_page, title="Account", icon="⚙️", url_path="account"),
}

try:
    page = st.navigation(list(PAGES.values()), position="top")
except TypeError:  # older Streamlit without a top menu: use the sidebar menu
    page = st.navigation(list(PAGES.values()))
page.run()
