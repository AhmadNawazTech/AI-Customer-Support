import os
import secrets

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from database import get_conversations
from ticket_manager import get_tickets, update_ticket_status


# ------------------------------------------------------------
# PAGE CONFIGURATION
# ------------------------------------------------------------
st.set_page_config(
    page_title="TechStore Admin Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD")
STATUS_OPTIONS = ["Open", "In Progress", "Resolved"]


# ------------------------------------------------------------
# THEME: MATCH THE TECHSTORE CUSTOMER CHAT UI
# ------------------------------------------------------------
st.markdown(
    """
    <style>
        :root {
            color-scheme: dark !important;
            --background-color: #171717;
            --secondary-background-color: #202020;
            --text-color: #eeeeee;
            --primary-color: #7ca7d8;
        }

        html, body, [data-testid="stAppViewContainer"], .stApp {
            background: #171717 !important;
            color: #eeeeee !important;
        }

        [data-testid="stHeader"] {
            background: rgba(23, 23, 23, 0.96) !important;
        }

        [data-testid="stMain"] {
            background: #171717 !important;
        }

        .block-container {
            max-width: 1280px;
            padding-top: 1.6rem;
            padding-bottom: 3rem;
        }

        #MainMenu, footer {
            visibility: hidden;
        }

        /* Base text: explicit colors prevent low-contrast theme inheritance. */
        .stApp, .stApp p, .stApp label, .stApp li,
        .stApp [data-testid="stMarkdownContainer"] {
            color: #e7e7e7;
        }

        h1, h2, h3, h4, h5,
        .stMarkdown h1, .stMarkdown h2, .stMarkdown h3,
        .stMarkdown h4 {
            color: #f2f2f2 !important;
        }

        [data-testid="stCaptionContainer"],
        .stCaption, small {
            color: #a5a5a5 !important;
        }

        /* Shared TechStore navy header */
        .admin-hero {
            background: linear-gradient(110deg, #14243d 0%, #1d385d 100%);
            border: 1px solid #304b6d;
            border-radius: 16px;
            padding: 25px 28px;
            margin-bottom: 22px;
        }

        .admin-kicker {
            color: #b8c9dc !important;
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.13em;
            text-transform: uppercase;
            margin-bottom: 8px;
        }

        .admin-hero h1 {
            color: #ffffff !important;
            font-size: clamp(1.8rem, 3vw, 2.35rem);
            font-weight: 700;
            letter-spacing: -0.035em;
            margin: 0;
            line-height: 1.2;
        }

        .admin-hero p {
            color: #d0dbea !important;
            margin: 9px 0 0;
            font-size: 0.94rem;
        }

        /* Sidebar */
        [data-testid="stSidebar"] {
            background: #202020 !important;
            border-right: 1px solid #383838 !important;
        }

        [data-testid="stSidebar"] > div:first-child {
            background: #202020 !important;
            padding-top: 1.45rem;
        }

        [data-testid="stSidebar"] h1,
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3,
        [data-testid="stSidebar"] p,
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
            color: #e8e8e8 !important;
        }

        .sidebar-brand {
            color: #ffffff !important;
            font-size: 1.15rem;
            font-weight: 750;
            letter-spacing: -0.02em;
            margin-bottom: 3px;
        }

        .sidebar-subtitle {
            color: #a9a9a9 !important;
            font-size: 0.83rem;
            margin-bottom: 1.15rem;
        }

        .sidebar-note {
            background: #292929;
            border: 1px solid #3b3b3b;
            border-radius: 11px;
            padding: 12px 13px;
            color: #c3c3c3 !important;
            font-size: 0.82rem;
            line-height: 1.5;
        }

        /* KPI cards */
        [data-testid="stMetric"] {
            background: #202020 !important;
            border: 1px solid #383838 !important;
            border-radius: 13px !important;
            padding: 1rem 1.1rem !important;
            box-shadow: none !important;
        }

        [data-testid="stMetricLabel"],
        [data-testid="stMetricLabel"] p {
            color: #bcbcbc !important;
            font-size: 0.83rem !important;
        }

        [data-testid="stMetricValue"],
        [data-testid="stMetricValue"] div {
            color: #f5f5f5 !important;
            font-weight: 700 !important;
        }

        /* Tabs */
        [data-testid="stTabs"] [role="tablist"] {
            border-bottom: 1px solid #3b3b3b;
            gap: 8px;
        }

        [data-testid="stTabs"] button[role="tab"] {
            color: #b7b7b7 !important;
            font-weight: 600;
        }

        [data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
            color: #ffffff !important;
        }

        [data-testid="stTabs"] button[role="tab"] p {
            color: inherit !important;
        }

        /* Expander and form surfaces */
        [data-testid="stExpander"] {
            background: #202020 !important;
            border: 1px solid #3a3a3a !important;
            border-radius: 12px !important;
            margin-bottom: 9px;
        }

        [data-testid="stExpander"] summary,
        [data-testid="stExpander"] summary p {
            color: #eeeeee !important;
        }

        [data-testid="stForm"] {
            background: #202020 !important;
            border: 1px solid #3a3a3a !important;
            border-radius: 14px !important;
            padding: 1.15rem !important;
        }

        /* Inputs and select boxes */
        [data-testid="stTextInput"] input,
        [data-testid="stTextArea"] textarea,
        [data-baseweb="select"] > div,
        [data-baseweb="input"] > div {
            background: #292929 !important;
            color: #f0f0f0 !important;
            border-color: #484848 !important;
            border-radius: 9px !important;
        }

        [data-testid="stTextInput"] input::placeholder,
        [data-testid="stTextArea"] textarea::placeholder {
            color: #999999 !important;
        }

        [data-baseweb="select"] *,
        [data-baseweb="popover"] *,
        [role="listbox"] * {
            color: #eeeeee !important;
        }

        [data-baseweb="popover"] ul,
        [role="listbox"] {
            background: #292929 !important;
        }

        /* Buttons */
        .stButton > button,
        .stFormSubmitButton > button {
            background: #292929 !important;
            color: #f1f1f1 !important;
            border: 1px solid #484848 !important;
            border-radius: 9px !important;
            min-height: 2.45rem;
            font-weight: 600;
            transition: background 0.15s ease, border-color 0.15s ease;
        }

        .stButton > button:hover,
        .stFormSubmitButton > button:hover {
            background: #343434 !important;
            border-color: #666666 !important;
            color: #ffffff !important;
        }

        /* Neutral divider and progress */
        [data-testid="stDivider"] {
            border-color: #3a3a3a !important;
        }

        [data-testid="stProgress"] > div > div {
            background: #617f9f !important;
        }

        /* Overview status bars */
        .status-card {
            background: #202020;
            border: 1px solid #383838;
            border-radius: 12px;
            padding: 13px 15px;
            margin-bottom: 10px;
        }

        .status-topline {
            display: flex;
            align-items: center;
            justify-content: space-between;
            color: #d7d7d7;
            font-size: 0.88rem;
            margin-bottom: 9px;
        }

        .status-count {
            color: #ffffff !important;
            font-weight: 700;
        }

        .status-track {
            height: 7px;
            border-radius: 20px;
            overflow: hidden;
            background: #3a3a3a;
        }

        .status-fill {
            height: 100%;
            border-radius: 20px;
        }

        .fill-open { background: #7899bd; }
        .fill-progress { background: #a18e70; }
        .fill-resolved { background: #789987; }

        .section-title {
            color: #f1f1f1 !important;
            font-size: 1.08rem;
            font-weight: 700;
            margin: 0 0 4px;
        }

        .section-subtitle {
            color: #a7a7a7 !important;
            font-size: 0.86rem;
            margin-bottom: 1rem;
        }

        .empty-state {
            background: #202020;
            border: 1px dashed #484848;
            border-radius: 12px;
            color: #b8b8b8 !important;
            padding: 1.3rem;
            text-align: center;
        }

        .footer-note {
            color: #858585 !important;
            font-size: 0.78rem;
        }

        /* Login page */
        .login-wrap {
            max-width: 470px;
            margin: 4.2rem auto 0;
        }

        .login-heading {
            text-align: center;
            margin-bottom: 1.3rem;
        }

        .login-mark {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 58px;
            height: 58px;
            border-radius: 16px;
            background: #243b58;
            border: 1px solid #3a587b;
            color: #e6eef8 !important;
            font-size: 1.65rem;
            margin-bottom: 14px;
        }

        .login-heading h1 {
            color: #ffffff !important;
            font-size: 1.75rem;
            font-weight: 700;
            margin: 0;
        }

        .login-heading p {
            color: #a9a9a9 !important;
            font-size: 0.9rem;
            margin-top: 7px;
        }

        .login-footnote {
            text-align: center;
            color: #8f8f8f !important;
            font-size: 0.78rem;
            margin-top: 1rem;
        }

        @media (max-width: 768px) {
            .block-container {
                padding: 1rem 0.8rem 2rem;
            }

            .admin-hero {
                padding: 20px 17px;
                border-radius: 13px;
            }

            .login-wrap {
                margin-top: 2rem;
            }
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# ------------------------------------------------------------
# HELPER FUNCTIONS
# ------------------------------------------------------------
def cell(row, index, default=""):
    """Safely read values from tuple/list rows returned by the database."""
    try:
        value = row[index]
        return default if value is None else value
    except (IndexError, KeyError, TypeError):
        return default


def show_empty_state(message):
    st.markdown(
        f'<div class="empty-state">{message}</div>',
        unsafe_allow_html=True,
    )


def render_status_bar(label, count, total, fill_class):
    """Render a small theme-consistent status bar without a chart theme mismatch."""
    percentage = (count / total * 100) if total else 0
    st.markdown(
        f"""
        <div class="status-card">
            <div class="status-topline">
                <span>{label}</span>
                <span class="status-count">{count}</span>
            </div>
            <div class="status-track">
                <div class="status-fill {fill_class}" style="width: {percentage:.1f}%"></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ------------------------------------------------------------
# ADMIN LOGIN
# ------------------------------------------------------------
if not ADMIN_PASSWORD:
    st.markdown(
        """
        <div class="login-wrap">
            <div class="login-heading">
                <div class="login-mark">🔒</div>
                <h1>Admin setup required</h1>
                <p>Add ADMIN_PASSWORD to your .env file to enable dashboard access.</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.stop()

if "admin_authenticated" not in st.session_state:
    st.session_state.admin_authenticated = False

if not st.session_state.admin_authenticated:
    # Hide the empty navigation rail on the login screen.
    st.markdown(
        "<style>[data-testid='stSidebar'] {display: none !important;}</style>",
        unsafe_allow_html=True,
    )

    left_space, login_col, right_space = st.columns([1, 1.15, 1])
    with login_col:
        st.markdown(
            """
            <div class="login-wrap">
                <div class="login-heading">
                    <div class="login-mark">🔐</div>
                    <h1>Welcome back</h1>
                    <p>Sign in to manage TechStore customer support.</p>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.form("admin_login_form", clear_on_submit=False):
            st.markdown("**Administrator password**")
            password = st.text_input(
                "Admin password",
                type="password",
                placeholder="Enter your admin password",
                label_visibility="collapsed",
            )
            submitted = st.form_submit_button("Sign in", use_container_width=True)

        st.markdown(
            '<div class="login-footnote">🔒 Secure administrator access · TechStore</div>',
            unsafe_allow_html=True,
        )

    if submitted:
        if secrets.compare_digest(password, ADMIN_PASSWORD):
            st.session_state.admin_authenticated = True
            st.rerun()
        else:
            st.error("Incorrect password. Please try again.")

    st.stop()


# ------------------------------------------------------------
# SIDEBAR
# ------------------------------------------------------------
with st.sidebar:
    st.markdown('<div class="sidebar-brand">TechStore</div>', unsafe_allow_html=True)
    st.markdown('<div class="sidebar-subtitle">Support administration</div>', unsafe_allow_html=True)
    st.divider()
    st.caption("SIGNED IN AS")
    st.markdown("**Administrator**")

    st.write("")
    if st.button("↻  Refresh dashboard", use_container_width=True):
        st.rerun()

    if st.button("Sign out", use_container_width=True):
        st.session_state.admin_authenticated = False
        st.rerun()

    st.divider()
    st.markdown(
        '<div class="sidebar-note">Manage support requests and review customer conversations from one place.</div>',
        unsafe_allow_html=True,
    )


# ------------------------------------------------------------
# LOAD DASHBOARD DATA
# ------------------------------------------------------------
try:
    conversations = get_conversations() or []
    tickets = get_tickets() or []
except Exception:
    st.error("The dashboard could not load data. Check the database connection and try refreshing.")
    st.stop()

open_tickets = sum(1 for ticket in tickets if cell(ticket, 4) == "Open")
in_progress_tickets = sum(1 for ticket in tickets if cell(ticket, 4) == "In Progress")
resolved_tickets = sum(1 for ticket in tickets if cell(ticket, 4) == "Resolved")


# ------------------------------------------------------------
# DASHBOARD HEADER
# ------------------------------------------------------------
st.markdown(
    """
    <div class="admin-hero">
        <div class="admin-kicker">CUSTOMER OPERATIONS</div>
        <h1>TechStore Admin Dashboard</h1>
        <p>Monitor support activity, manage tickets, and review customer conversations.</p>
    </div>
    """,
    unsafe_allow_html=True,
)


# ------------------------------------------------------------
# KPI CARDS
# ------------------------------------------------------------
metric_cols = st.columns(4)
metric_cols[0].metric("Total conversations", len(conversations))
metric_cols[1].metric("Total tickets", len(tickets))
metric_cols[2].metric("Open tickets", open_tickets)
metric_cols[3].metric("Resolved tickets", resolved_tickets)

st.write("")


# ------------------------------------------------------------
# DASHBOARD TABS
# ------------------------------------------------------------
overview_tab, tickets_tab, conversations_tab = st.tabs(
    ["Overview", "Support tickets", "Conversations"]
)

with overview_tab:
    st.markdown('<div class="section-title">Support overview</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="section-subtitle">Current ticket distribution and support workload.</div>',
        unsafe_allow_html=True,
    )

    chart_col, summary_col = st.columns([1.2, 1])

    with chart_col:
        st.markdown("#### Ticket status")
        total_tickets = len(tickets)
        render_status_bar("Open", open_tickets, total_tickets, "fill-open")
        render_status_bar("In progress", in_progress_tickets, total_tickets, "fill-progress")
        render_status_bar("Resolved", resolved_tickets, total_tickets, "fill-resolved")

    with summary_col:
        st.markdown("#### Workspace summary")
        st.markdown(
            f"""
            <div class="status-card">
                <div class="status-topline"><span>Customer conversations</span><span class="status-count">{len(conversations)}</span></div>
                <div style="color:#a9a9a9;font-size:0.82rem;">Saved conversation records</div>
            </div>
            <div class="status-card">
                <div class="status-topline"><span>Tickets needing attention</span><span class="status-count">{open_tickets + in_progress_tickets}</span></div>
                <div style="color:#a9a9a9;font-size:0.82rem;">Open or in-progress requests</div>
            </div>
            <div class="status-card">
                <div class="status-topline"><span>Resolved tickets</span><span class="status-count">{resolved_tickets}</span></div>
                <div style="color:#a9a9a9;font-size:0.82rem;">Requests marked as resolved</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


with tickets_tab:
    st.markdown('<div class="section-title">Support tickets</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="section-subtitle">Review customer issues and update their progress.</div>',
        unsafe_allow_html=True,
    )

    filter_col, search_col = st.columns([1, 2])
    with filter_col:
        status_filter = st.selectbox(
            "Filter by status",
            ["All", *STATUS_OPTIONS],
            key="ticket_status_filter",
        )
    with search_col:
        ticket_search = st.text_input(
            "Search tickets",
            placeholder="Search by customer, email, or issue...",
            key="ticket_search",
        )

    filtered_tickets = []
    for ticket in tickets:
        ticket_status = str(cell(ticket, 4, ""))
        searchable_text = " ".join(
            str(cell(ticket, index, "")) for index in range(6)
        ).casefold()
        matches_status = status_filter == "All" or ticket_status == status_filter
        matches_search = ticket_search.strip().casefold() in searchable_text
        if matches_status and matches_search:
            filtered_tickets.append(ticket)

    st.caption(f"Showing {len(filtered_tickets)} of {len(tickets)} ticket(s)")

    if filtered_tickets:
        for ticket in filtered_tickets:
            ticket_id = cell(ticket, 0, "N/A")
            customer_name = cell(ticket, 1, "Unknown customer")
            email = cell(ticket, 2, "Not provided")
            issue = cell(ticket, 3, "No issue description provided")
            current_status = str(cell(ticket, 4, "Open"))
            created_at = cell(ticket, 5, "Not available")
            selected_status = current_status if current_status in STATUS_OPTIONS else "Open"

            with st.expander(f"Ticket #{ticket_id}  ·  {customer_name}  ·  {current_status}"):
                detail_col, status_col = st.columns([1.6, 1])

                with detail_col:
                    st.markdown("**Customer**")
                    st.write(customer_name)
                    st.markdown("**Email**")
                    st.write(email)
                    st.markdown("**Issue description**")
                    st.write(issue)
                    st.caption(f"Created: {created_at}")

                with status_col:
                    st.markdown("**Ticket status**")
                    new_status = st.selectbox(
                        "Update status",
                        STATUS_OPTIONS,
                        index=STATUS_OPTIONS.index(selected_status),
                        key=f"status_{ticket_id}",
                        label_visibility="collapsed",
                    )

                    if st.button("Save status", key=f"save_{ticket_id}", use_container_width=True):
                        try:
                            update_ticket_status(ticket_id, new_status)
                            st.success("Ticket status updated.")
                            st.rerun()
                        except Exception:
                            st.error("Could not update this ticket. Please try again.")
    else:
        show_empty_state("No tickets match the selected filters.")


with conversations_tab:
    st.markdown('<div class="section-title">Customer conversations</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="section-subtitle">Search and review conversation records saved by TechStore.</div>',
        unsafe_allow_html=True,
    )

    conversation_search = st.text_input(
        "Search conversations",
        placeholder="Search by customer or saved AI response...",
        key="conversation_search",
    )

    filtered_conversations = []
    for conversation in conversations:
        customer = str(cell(conversation, 1, ""))
        ai_response = str(cell(conversation, 2, ""))
        searchable_text = f"{customer} {ai_response}".casefold()
        if conversation_search.strip().casefold() in searchable_text:
            filtered_conversations.append(conversation)

    st.caption(
        f"Showing {len(filtered_conversations)} of {len(conversations)} conversation record(s)"
    )

    if filtered_conversations:
        for conversation in filtered_conversations:
            conversation_id = cell(conversation, 0, "N/A")
            customer = cell(conversation, 1, "Unknown customer")
            ai_response = cell(conversation, 2, "No response saved")
            conversation_date = cell(conversation, 3, "Not available")

            with st.expander(f"Conversation #{conversation_id}  ·  {customer}"):
                st.markdown("**Customer**")
                st.write(customer)
                st.markdown("**Saved AI response**")
                st.write(ai_response)
                st.caption(f"Date: {conversation_date}")
    else:
        show_empty_state("No conversations match your search.")


st.divider()
st.markdown(
    '<div class="footer-note">TechStore Admin · Customer support operations</div>',
    unsafe_allow_html=True,
)