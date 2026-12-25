import os
from datetime import datetime

import pandas as pd
import streamlit as st

from ai_engine import analyze_complaint
from database import (
    add_complaint, authenticate, create_user, get_all_complaints,
    get_complaint_by_ticket, get_user_complaints, init_db, update_status,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

st.set_page_config(page_title="CivicEye AI | Smart City", page_icon="🛡️", layout="wide")
init_db()

st.markdown("""
<style>
/* CivicEye AI: consistent light theme and readable contrast */
.stApp {
    background: linear-gradient(135deg, #f4f8fc 0%, #eaf1f7 100%);
    color: #172b4d;
}
[data-testid="stAppViewContainer"] { background: transparent; }
[data-testid="stHeader"] { background: rgba(255,255,255,0.85); }
.block-container { padding-top: 1.5rem; max-width: 1200px; }

/* Force readable text throughout the app */
h1, h2, h3, h4, h5, h6,
p, label, li, [data-testid="stMarkdownContainer"],
[data-testid="stWidgetLabel"], [data-testid="stCaptionContainer"] {
    color: #172b4d !important;
}
[data-testid="stSidebar"] {
    background: #172b4d;
}
[data-testid="stSidebar"] * {
    color: #f8fafc !important;
}
.hero {
    background: linear-gradient(110deg, #102a43, #176b87);
    padding: 28px 30px;
    border-radius: 18px;
    color: white;
    margin-bottom: 18px;
}
.hero h1 { color: white !important; margin: 0; font-size: 2.25rem; }
.hero p { color: #d9edf5 !important; margin: 8px 0 0 0; font-size: 1.05rem; }
.small-note { color: #526579; font-size: 0.88rem; }

/* Inputs */
.stTextInput input, .stTextArea textarea, .stNumberInput input {
    background: #ffffff !important;
    color: #172b4d !important;
    border: 1px solid #b8c7d6 !important;
    border-radius: 9px !important;
}
.stSelectbox [data-baseweb="select"] > div {
    background: #ffffff !important;
    color: #172b4d !important;
}
.stTextInput input::placeholder, .stTextArea textarea::placeholder {
    color: #718096 !important;
}
[data-testid="stMetric"] {
    background: white;
    padding: 15px;
    border-radius: 13px;
    border: 1px solid #e3ebf2;
}
.stButton button, [data-testid="stFormSubmitButton"] button {
    border-radius: 9px;
    font-weight: 600;
}
</style>
""", unsafe_allow_html=True)

if "user" not in st.session_state:
    st.session_state.user = None


def hero():
    st.markdown("""<div class='hero'><h1>🛡️ CivicEye AI</h1>
    <p>Smarter Cities. Safer Communities. — Report, track and manage community issues.</p></div>""", unsafe_allow_html=True)


def show_auth():
    hero()
    st.subheader("Welcome to CivicEye AI")
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("### 🔐 Login")
        with st.form("login_form"):
            username = st.text_input("Username", key="login_username")
            password = st.text_input("Password", type="password", key="login_password")
            submitted = st.form_submit_button("Login", use_container_width=True)
        if submitted:
            user = authenticate(username, password)
            if user:
                st.session_state.user = user
                st.success("Login successful!")
                st.rerun()
            else:
                st.error("Incorrect username or password.")
        st.info("Demo admin: **admin** / **Admin@123**")
    with right:
        st.markdown("### 📝 Create Citizen Account")
        with st.form("register_form"):
            name = st.text_input("Full name")
            new_username = st.text_input("Choose username")
            new_password = st.text_input("Create password", type="password")
            confirm = st.text_input("Confirm password", type="password")
            register = st.form_submit_button("Create Account", use_container_width=True)
        if register:
            if not name.strip() or not new_username.strip() or not new_password:
                st.error("Please complete all fields.")
            elif len(new_password) < 6:
                st.error("Password must contain at least 6 characters.")
            elif new_password != confirm:
                st.error("Passwords do not match.")
            else:
                ok, message = create_user(name, new_username, new_password)
                (st.success if ok else st.error)(message)
    st.divider()
    st.markdown("**What can you report?** Gas leakage • Fire emergency • Water supply • Electricity • Road damage")


def citizen_portal(user):
    hero()
    st.write(f"Welcome, **{user['full_name']}**")
    tab1, tab2, tab3 = st.tabs(["➕ Submit Complaint", "📋 My Complaints", "🔎 Track Ticket"])
    with tab1:
        st.subheader("Report a Community Issue")
        st.warning("For an immediate fire or suspected gas leak, move to a safe place and contact the relevant emergency service. This prototype does not contact responders automatically.")
        with st.form("complaint_form"):
            category = st.selectbox("Complaint category", ["Auto Detect", "Gas Leakage", "Fire Emergency", "Water Supply", "Electricity", "Road Damage", "Other"])
            description = st.text_area("Describe the issue", placeholder="Example: Strong gas smell near the main road...")
            location = st.text_input("Area / street / landmark", placeholder="Example: Gulshan-e-Iqbal, Block 7")
            col1, col2 = st.columns(2)
            with col1:
                latitude = st.number_input("Latitude (optional)", value=0.0, format="%.6f", help="Enter coordinates if known; otherwise leave 0.")
            with col2:
                longitude = st.number_input("Longitude (optional)", value=0.0, format="%.6f", help="Enter coordinates if known; otherwise leave 0.")
            image_file = st.file_uploader("Upload a photo (optional)", type=["png", "jpg", "jpeg"])
            submit = st.form_submit_button("Analyze & Submit Complaint", use_container_width=True)
        if submit:
            if len(description.strip()) < 8 or not location.strip():
                st.error("Please enter a description (at least 8 characters) and location.")
            else:
                analysis = analyze_complaint(description, category)
                final_category = analysis["category"] if category == "Auto Detect" else category
                saved_path = None
                if image_file:
                    ext = os.path.splitext(image_file.name)[1].lower()
                    safe_name = f"{user['id']}_{datetime.now():%Y%m%d%H%M%S}{ext}"
                    saved_path = os.path.join(UPLOAD_DIR, safe_name)
                    with open(saved_path, "wb") as f:
                        f.write(image_file.getbuffer())
                ticket = add_complaint(
                    user["id"], final_category, description.strip(), location.strip(),
                    latitude if latitude else None, longitude if longitude else None,
                    analysis["priority"], analysis["reason"], saved_path,
                )
                st.success(f"Complaint submitted! Your ticket ID is **{ticket}**")
                st.info(f"AI category: **{final_category}** | Suggested priority: **{analysis['priority']}**")
                st.caption(analysis["confidence_note"])
    with tab2:
        st.subheader("Your Submitted Complaints")
        rows = get_user_complaints(user["id"])
        if rows:
            df = pd.DataFrame([dict(r) for r in rows])
            st.dataframe(df[["ticket_id", "category", "location", "priority", "status", "created_at"]], use_container_width=True, hide_index=True)
        else:
            st.info("You have not submitted any complaints yet.")
    with tab3:
        st.subheader("Track a Complaint")
        ticket_input = st.text_input("Enter your ticket ID", placeholder="CE-261225-0001")
        if st.button("Check Status"):
            row = get_complaint_by_ticket(ticket_input)
            if row and row["user_id"] == user["id"]:
                st.success(f"{row['ticket_id']} — {row['status']}")
                st.write("**Category:**", row["category"])
                st.write("**Location:**", row["location"])
                st.write("**Priority:**", row["priority"])
                st.write("**Description:**", row["description"])
            else:
                st.error("Ticket not found in your account.")


def admin_portal(user):
    hero()
    st.write(f"Administrator: **{user['full_name']}**")
    rows = get_all_complaints()
    df = pd.DataFrame([dict(r) for r in rows]) if rows else pd.DataFrame()
    total = len(df)
    high = int((df["priority"] == "High").sum()) if total else 0
    pending = int((df["status"].isin(["Submitted", "Under Review"])).sum()) if total else 0
    resolved = int((df["status"] == "Resolved").sum()) if total else 0
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Reports", total)
    m2.metric("High Priority", high)
    m3.metric("Pending / Review", pending)
    m4.metric("Resolved", resolved)
    st.divider()
    if not total:
        st.info("No complaints have been submitted yet. Create a citizen account in another browser/session to test the workflow.")
        return
    left, right = st.columns(2)
    with left:
        st.markdown("#### Complaints by Category")
        st.bar_chart(df["category"].value_counts())
    with right:
        st.markdown("#### Complaints by Status")
        st.bar_chart(df["status"].value_counts())
    st.markdown("#### All Complaints")
    st.dataframe(df[["ticket_id", "full_name", "category", "location", "priority", "status", "created_at"]], use_container_width=True, hide_index=True)
    st.markdown("#### Manage Complaint")
    selected = st.selectbox("Select ticket", df["ticket_id"].tolist())
    selected_row = next(r for r in rows if r["ticket_id"] == selected)
    st.write(f"**{selected_row['category']}** — {selected_row['location']}")
    st.write(selected_row["description"])
    new_status = st.selectbox("Update status", ["Submitted", "Under Review", "Assigned", "Resolved", "Rejected"], index=["Submitted", "Under Review", "Assigned", "Resolved", "Rejected"].index(selected_row["status"]))
    if st.button("Save Status Update", use_container_width=True):
        update_status(selected_row["id"], new_status)
        st.success("Complaint status updated.")
        st.rerun()


with st.sidebar:
    st.title("🛡️ CivicEye AI")
    st.caption("Community reporting platform")
    if st.session_state.user:
        current = st.session_state.user
        st.success(f"Logged in as {current['role'].title()}")
        page = st.radio("Navigation", ["Dashboard", "About Project"])
        if st.button("Logout", use_container_width=True):
            st.session_state.user = None
            st.rerun()
    else:
        st.caption("Please login or create an account to continue.")
        page = "Login"

if not st.session_state.user:
    show_auth()
elif page == "About Project":
    hero()
    st.subheader("About CivicEye AI")
    st.write("CivicEye AI is a Python-based prototype for reporting and managing public infrastructure and safety complaints.")
    st.markdown("""
    **Technology used**
    - Python — application logic
    - Streamlit — interactive web interface
    - SQLite — persistent database
    - Pandas — dashboard analytics
    - Explainable keyword-based AI baseline — complaint categorization and priority suggestion

    **Limitations:** This educational prototype does not connect to gas sensors, fire alarms, utility providers, or emergency dispatch systems. AI suggestions require human verification. Uploaded images are stored locally.
    """)
else:
    if st.session_state.user["role"] == "admin":
        admin_portal(st.session_state.user)
    else:
        citizen_portal(st.session_state.user)

st.divider()
st.caption("CivicEye AI • Educational prototype • Always verify emergencies with official services.")
