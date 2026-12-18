import streamlit as st

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="RupiOne | Smart Finance",
    page_icon="💎",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- CUSTOM CSS INJECTION ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', sans-serif;
    }

    /* Hide default Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}

    /* Subtle radial background glow */
    .stApp {
        background: radial-gradient(circle at 15% 10%, rgba(99, 102, 241, 0.14), transparent 35%),
                    radial-gradient(circle at 85% 90%, rgba(16, 185, 129, 0.10), transparent 35%),
                    #0B0F19;
    }

    /* Hero Banner */
    .hero-box {
        background: linear-gradient(135deg, rgba(99, 102, 241, 0.18), rgba(16, 185, 129, 0.12));
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 20px;
        padding: 2rem 2.5rem;
        margin-bottom: 1.5rem;
        backdrop-filter: blur(12px);
    }
    .hero-title {
        font-size: 2.4rem;
        font-weight: 800;
        background: linear-gradient(90deg, #FFFFFF 0%, #A5B4FC 55%, #34D399 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0;
    }
    .hero-subtitle {
        color: #94A3B8;
        font-size: 1.05rem;
        margin-top: 0.4rem;
    }

    /* Glassmorphic KPI Cards */
    .kpi-card {
        background: rgba(19, 26, 42, 0.75);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 16px;
        padding: 1.25rem 1.5rem;
        transition: transform 0.2s ease, border-color 0.2s ease;
    }
    .kpi-card:hover {
        transform: translateY(-4px);
        border-color: rgba(99, 102, 241, 0.5);
    }
    .kpi-label {
        color: #94A3B8;
        font-size: 0.85rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .kpi-value {
        color: #F8FAFC;
        font-size: 1.85rem;
        font-weight: 700;
        margin: 0.35rem 0;
    }
    .kpi-delta-pos { color: #34D399; font-size: 0.85rem; font-weight: 600; }
    .kpi-delta-neg { color: #FB7185; font-size: 0.85rem; font-weight: 600; }

    /* Primary Buttons */
    .stButton > button {
        background: linear-gradient(90deg, #6366F1 0%, #4F46E5 100%);
        color: white;
        border: none;
        border-radius: 12px;
        padding: 0.6rem 1.4rem;
        font-weight: 600;
        transition: all 0.2s ease;
        box-shadow: 0 4px 14px rgba(99, 102, 241, 0.35);
    }
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 20px rgba(99, 102, 241, 0.55);
        color: white;
    }

    /* Tabs Styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 10px;
        background-color: rgba(19, 26, 42, 0.6);
        padding: 6px;
        border-radius: 14px;
        border: 1px solid rgba(255, 255, 255, 0.06);
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 10px;
        padding: 8px 18px;
        color: #94A3B8;
        font-weight: 600;
    }
    .stTabs [aria-selected="true"] {
        background-color: #6366F1 !important;
        color: #FFFFFF !important;
    }
</style>
""", unsafe_allow_html=True)

# --- SIDEBAR ---
with st.sidebar:
    st.markdown("## 💎 RupiOne")
    st.caption("Group 13 • Smart Financial Suite")
    st.divider()
    
    # Replace these with your app's actual controls/filters
    user_mode = st.selectbox("Workspace Mode", ["Personal", "Business", "Analytics"])
    currency = st.radio("Display Currency", ["INR (₹)", "USD ($)", "EUR (€)"], horizontal=True)
    
    st.divider()
    st.info("Tip: Plug your existing sidebar filters or navigation links right here.")

# --- HERO HEADER ---
st.markdown("""
<div class="hero-box">
    <h1 class="hero-title">RupiOne Dashboard</h1>
    <p class="hero-subtitle">A cleaner, faster, and smarter way to manage your finances.</p>
</div>
""", unsafe_allow_html=True)

# --- KPI ROW ---
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown("""
    <div class="kpi-card">
        <div class="kpi-label">Total Balance</div>
        <div class="kpi-value">₹1,42,500</div>
        <div class="kpi-delta-pos">▲ +12.4% this month</div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div class="kpi-card">
        <div class="kpi-label">Monthly Spend</div>
        <div class="kpi-value">₹34,200</div>
        <div class="kpi-delta-neg">▼ -4.2% vs budget</div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown("""
    <div class="kpi-card">
        <div class="kpi-label">Savings Rate</div>
        <div class="kpi-value">28.5%</div>
        <div class="kpi-delta-pos">▲ On track</div>
    </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown("""
    <div class="kpi-card">
        <div class="kpi-label">Active Goals</div>
        <div class="kpi-value">4 Goals</div>
        <div class="kpi-delta-pos">75% avg. progress</div>
    </div>
    """, unsafe_allow_html=True)

st.write("")  # Vertical spacing

# --- MAIN WORKSPACE TABS ---
tab1, tab2, tab3 = st.tabs(["📊 Overview", "⚡ Quick Action", "⚙️ Settings"])

with tab1:
    left, right = st.columns([2, 1])
    with left:
        st.subheader("Activity & Trends")
        # Drop your Plotly / Altair / Matplotlib chart here
        st.bar_chart({"Income": [40, 55, 60, 75], "Expense": [25, 30, 28, 34]})
    with right:
        st.subheader("Quick Summary")
        st.success("Your spending is 15% lower than last week.")
        if st.button("Generate Report", use_container_width=True):
            st.toast("Report generated successfully!", icon="✅")

with tab2:
    st.subheader("Add New Entry")
    with st.form("entry_form"):
        c1, c2 = st.columns(2)
        title = c1.text_input("Title / Description", placeholder="e.g., Groceries")
        amount = c2.number_input("Amount", min_value=0.0, step=100.0)
        submitted = st.form_submit_button("Save Entry", use_container_width=True)
        if submitted:
            st.success(f"Saved: {title} — {amount}")

with tab3:
    st.subheader("Preferences")
    st.toggle("Enable Smart Alerts", value=True)
    st.toggle("Compact View", value=False)
