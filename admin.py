"""Authenticated TechStore support dashboard with admin/agent RBAC."""

import logging

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from auth import (
    authenticate_staff,
    bootstrap_admin_from_secrets,
    create_agent_account,
    generate_agent_temporary_password,
    get_staff_profile,
    list_staff_agents,
    set_agent_active,
    set_own_password,
    validate_new_password,
)
from database import create_database, get_conversations
from ticket_manager import assign_ticket, get_tickets, update_ticket_status


st.set_page_config(
    page_title="TechStore Support Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

STATUS_OPTIONS = ["Open", "In Progress", "Resolved"]
logger = logging.getLogger(__name__)

try:
    create_database()
    bootstrap_status = bootstrap_admin_from_secrets()
except Exception as exc:
    logger.exception("Staff authentication initialization failed")
    bootstrap_status = "error"
    startup_error = str(exc)
else:
    startup_error = None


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
# AUTHENTICATION
# ------------------------------------------------------------
def clear_staff_session():
    st.session_state.pop("staff_user_id", None)
    st.session_state.pop("new_agent_credentials", None)
    st.session_state.pop("agent_reset_credentials", None)
    st.rerun()


def render_login():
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
                    <h1>Staff sign in</h1>
                    <p>Sign in to manage TechStore customer support.</p>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if bootstrap_status == "error":
            st.error(f"Authentication setup failed: {startup_error}")
            st.stop()
        if bootstrap_status == "missing_configuration" and not st.session_state.get("staff_user_id"):
            st.warning(
                "The first administrator has not been created. Configure "
                "STAFF_BOOTSTRAP_EMAIL, STAFF_BOOTSTRAP_NAME, and "
                "STAFF_BOOTSTRAP_PASSWORD in your local .env or Streamlit Secrets."
            )

        with st.form("staff_login_form", clear_on_submit=True):
            email = st.text_input("Staff email", placeholder="staff@example.com")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Sign in", use_container_width=True)

        st.markdown(
            '<div class="login-footnote">🔒 Individual staff accounts · TechStore</div>',
            unsafe_allow_html=True,
        )
        if submitted:
            staff = authenticate_staff(email, password)
            if staff:
                st.session_state.staff_user_id = staff["id"]
                st.rerun()
            else:
                st.error("Email or password is incorrect, or this account is inactive.")


if "staff_user_id" not in st.session_state:
    render_login()
    st.stop()

current_staff = get_staff_profile(st.session_state.staff_user_id)
if not current_staff or not current_staff["is_active"]:
    st.error("This staff account is inactive or no longer exists. Please sign in again.")
    clear_staff_session()

if current_staff["must_change_password"]:
    st.markdown(
        """
        <div class="login-wrap">
            <div class="login-heading">
                <div class="login-mark">🔑</div>
                <h1>Change your temporary password</h1>
                <p>You must choose a new password before accessing the dashboard.</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    with st.form("mandatory_password_change", clear_on_submit=True):
        new_password = st.text_input("New password", type="password")
        confirm_password = st.text_input("Confirm new password", type="password")
        submitted = st.form_submit_button("Save new password", use_container_width=True)
    if submitted:
        if new_password != confirm_password:
            st.error("The passwords do not match.")
        else:
            try:
                validate_new_password(new_password)
                set_own_password(current_staff["id"], new_password)
                st.success("Password updated. Your account is ready.")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
            except Exception:
                logger.exception("Could not update staff password")
                st.error("Could not update your password. Please try again.")
    st.stop()


# ------------------------------------------------------------
# SIDEBAR
# ------------------------------------------------------------
with st.sidebar:
    st.markdown('<div class="sidebar-brand">TechStore</div>', unsafe_allow_html=True)
    st.markdown('<div class="sidebar-subtitle">Support administration</div>', unsafe_allow_html=True)
    st.divider()
    st.caption("SIGNED IN AS")
    st.markdown(f"**{current_staff['full_name']}**")
    st.caption(f"{current_staff['email']} · {'Administrator' if current_staff['role'] == 'admin' else 'Support Agent'}")
    st.write("")
    if st.button("↻  Refresh dashboard", use_container_width=True):
        st.rerun()
    if st.button("Sign out", use_container_width=True):
        clear_staff_session()
    st.divider()
    st.markdown(
        '<div class="sidebar-note">Your access is limited by your staff role and ticket assignments.</div>',
        unsafe_allow_html=True,
    )


# ------------------------------------------------------------
# LOAD AUTHORIZED DATA
# ------------------------------------------------------------
is_admin = current_staff["role"] == "admin"
try:
    tickets = get_tickets(current_staff["id"]) or []
    conversations = get_conversations() or [] if is_admin else []
    agents = list_staff_agents(current_staff["id"]) if is_admin else []
except Exception:
    logger.exception("Dashboard data loading failed")
    st.error("The dashboard could not load data. Check the database connection and your access.")
    st.stop()

open_tickets = sum(1 for ticket in tickets if cell(ticket, 4) == "Open")
in_progress_tickets = sum(1 for ticket in tickets if cell(ticket, 4) == "In Progress")
resolved_tickets = sum(1 for ticket in tickets if cell(ticket, 4) == "Resolved")

st.markdown(
    """
    <div class="admin-hero">
        <div class="admin-kicker">CUSTOMER OPERATIONS</div>
        <h1>TechStore Support Dashboard</h1>
        <p>Manage customer support with role-based access and secure ticket assignment.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

metric_cols = st.columns(4)
metric_cols[0].metric("Tickets you can access", len(tickets))
metric_cols[1].metric("Open tickets", open_tickets)
metric_cols[2].metric("In progress", in_progress_tickets)
metric_cols[3].metric("Resolved tickets", resolved_tickets)


# ------------------------------------------------------------
# TICKET WORKSPACE
# ------------------------------------------------------------
def render_ticket_workspace():
    filter_col, search_col = st.columns([1, 2])
    with filter_col:
        status_filter = st.selectbox("Filter by status", ["All", *STATUS_OPTIONS], key="ticket_status_filter")
    with search_col:
        ticket_search = st.text_input(
            "Search tickets",
            placeholder="Search by customer, email, or issue...",
            key="ticket_search",
        )

    filtered = []
    for ticket in tickets:
        ticket_status = str(cell(ticket, 4, ""))
        searchable = " ".join(str(cell(ticket, index, "")) for index in range(9)).casefold()
        if (status_filter == "All" or ticket_status == status_filter) and ticket_search.strip().casefold() in searchable:
            filtered.append(ticket)

    st.caption(f"Showing {len(filtered)} of {len(tickets)} accessible ticket(s)")
    if not filtered:
        show_empty_state("No tickets match your filters.")
        return

    agent_labels = {row[0]: f"{row[2]} ({row[1]})" for row in agents if bool(row[3])}
    assignment_options = [0, *agent_labels.keys()]

    for ticket in filtered:
        ticket_id = cell(ticket, 0, "N/A")
        customer_name = cell(ticket, 1, "Unknown customer")
        email = cell(ticket, 2, "Not provided")
        issue = cell(ticket, 3, "No issue description provided")
        current_status = str(cell(ticket, 4, "Open"))
        created_at = cell(ticket, 5, "Not available")
        assigned_to = cell(ticket, 6, None)
        assigned_agent = cell(ticket, 8, "Unassigned") or "Unassigned"

        with st.expander(f"Ticket #{ticket_id} · {customer_name} · {current_status}"):
            detail_col, control_col = st.columns([1.5, 1])
            with detail_col:
                st.markdown("**Customer**")
                st.write(customer_name)
                st.markdown("**Email**")
                st.write(email)
                st.markdown("**Issue description**")
                st.write(issue)
                st.caption(f"Created: {created_at}")
                st.caption(f"Assigned to: {assigned_agent}")

            with control_col:
                new_status = st.selectbox(
                    "Ticket status",
                    STATUS_OPTIONS,
                    index=STATUS_OPTIONS.index(current_status) if current_status in STATUS_OPTIONS else 0,
                    key=f"ticket_status_{ticket_id}",
                )
                if st.button("Save status", key=f"save_status_{ticket_id}", use_container_width=True):
                    try:
                        updated = update_ticket_status(ticket_id, new_status, current_staff["id"])
                        if updated:
                            st.success("Ticket status updated.")
                            st.rerun()
                        else:
                            st.error("You do not have permission to update this ticket.")
                    except Exception:
                        logger.exception("Ticket status update failed")
                        st.error("Could not update the ticket. Please try again.")

                if is_admin:
                    selected_agent = st.selectbox(
                        "Assign to support agent",
                        assignment_options,
                        index=assignment_options.index(assigned_to if assigned_to in agent_labels else 0),
                        format_func=lambda value: "Unassigned" if value == 0 else agent_labels.get(value, "Unavailable agent"),
                        key=f"ticket_assignee_{ticket_id}",
                    )
                    if st.button("Save assignment", key=f"save_assignment_{ticket_id}", use_container_width=True):
                        try:
                            changed = assign_ticket(ticket_id, None if selected_agent == 0 else selected_agent, current_staff["id"])
                            if changed:
                                st.success("Ticket assignment updated.")
                                st.rerun()
                            else:
                                st.error("Ticket was not found.")
                        except Exception as exc:
                            st.error(str(exc))

# ------------------------------------------------------------
# ROLE-SPECIFIC DASHBOARD
# ------------------------------------------------------------
if is_admin:
    overview_tab, tickets_tab, conversations_tab, staff_tab = st.tabs(
        ["Overview", "Support tickets", "Conversations", "Staff management"]
    )
    with overview_tab:
        st.markdown("#### Support overview")
        chart_col, summary_col = st.columns([1.2, 1])
        with chart_col:
            st.markdown("#### Ticket status")
            total_tickets = len(tickets)
            render_status_bar("Open", open_tickets, total_tickets, "fill-open")
            render_status_bar("In progress", in_progress_tickets, total_tickets, "fill-progress")
            render_status_bar("Resolved", resolved_tickets, total_tickets, "fill-resolved")
        with summary_col:
            st.markdown("#### Workspace summary")
            st.metric("Customer conversation records", len(conversations))
            st.metric("Unassigned tickets", sum(1 for ticket in tickets if cell(ticket, 6) is None))
            st.metric("Active support agents", sum(1 for agent in agents if bool(agent[3])))

    with tickets_tab:
        st.markdown("#### All support tickets")
        render_ticket_workspace()

    with conversations_tab:
        st.markdown("#### Customer conversations")
        conversation_search = st.text_input(
            "Search conversations",
            placeholder="Search by customer message or AI response...",
            key="conversation_search",
        )
        filtered_conversations = [
            item for item in conversations
            if conversation_search.strip().casefold() in f"{cell(item, 1, '')} {cell(item, 2, '')}".casefold()
        ]
        st.caption(f"Showing {len(filtered_conversations)} of {len(conversations)} conversation record(s)")
        if filtered_conversations:
            for conversation in filtered_conversations:
                with st.expander(f"Conversation #{cell(conversation, 0, 'N/A')} · {cell(conversation, 3, 'Date unavailable')}"):
                    st.markdown("**Customer message**")
                    st.write(cell(conversation, 1, ""))
                    st.markdown("**Assistant response**")
                    st.write(cell(conversation, 2, ""))
        else:
            show_empty_state("No conversations match your search.")

    with staff_tab:
        st.markdown("#### Create a support-agent account")
        st.caption("New agents receive a temporary password and must change it at first sign-in.")
        with st.form("create_agent_form", clear_on_submit=True):
            agent_name = st.text_input("Staff member name", placeholder="Alex Morgan")
            agent_email = st.text_input("Staff email", placeholder="agent@example.com")
            create_submitted = st.form_submit_button("Create support-agent account", use_container_width=True)
        if create_submitted:
            try:
                credentials = create_agent_account(current_staff["id"], agent_email, agent_name)
                st.session_state.new_agent_credentials = credentials
                st.success(f"Account created for {credentials['email']}.")
            except Exception as exc:
                st.error(str(exc))

        credentials = st.session_state.get("new_agent_credentials")
        if credentials:
            st.warning("Copy this temporary password now and deliver it securely to the staff member. It is shown only in this admin session.")
            st.code(credentials["temporary_password"])
            st.caption(f"Account: {credentials['full_name']} · {credentials['email']}")
            if st.button("I have copied the temporary password", key="ack_temp_password"):
                st.session_state.pop("new_agent_credentials", None)
                st.rerun()


        st.divider()
        st.markdown("#### Existing support agents")

        try:
            current_agents = list_staff_agents(current_staff["id"])

            if current_agents:
                for agent in current_agents:
                    agent_id, email, name, active, created_at = agent

                    item_col, reset_col, action_col = st.columns([2.5, 1.5, 1])

                    with item_col:
                        st.write(f"**{name}** · {email}")
                        st.caption(
                            f"{'Active' if bool(active) else 'Inactive'} · Created {created_at}"
                        )

                    with reset_col:
                        if st.button(
                            "Generate password",
                            key=f"generate_agent_password_{agent_id}",
                            use_container_width=True,
                        ):
                            try:
                                credentials = generate_agent_temporary_password(
                                    current_staff["id"], agent_id
                                )

                                if credentials:
                                    st.session_state["agent_reset_credentials"] = {
                                        "agent_id": agent_id,
                                        "email": email,
                                        "name": name,
                                        "temporary_password": credentials["temporary_password"],
                                    }
                                    st.success("New temporary password generated.")
                                else:
                                    st.error("Could not reset this agent's password.")

                            except Exception as exc:
                                st.error(str(exc))

                    with action_col:
                        button_label = "Deactivate" if bool(active) else "Reactivate"

                        if st.button(
                            button_label,
                            key=f"toggle_agent_{agent_id}",
                        ):
                            set_agent_active(
                                current_staff["id"], agent_id, not bool(active)
                            )
                            st.rerun()

            else:
                show_empty_state(
                    "No support-agent accounts have been created yet."
                )

        except Exception:
            logger.exception("Could not load staff accounts")
            st.error("Could not load staff accounts.")

        reset_credentials = st.session_state.get("agent_reset_credentials")

        if reset_credentials:
            st.divider()
            st.warning(
                "Copy this temporary password and send it securely to the agent. "
                "It will be hidden after you acknowledge copying it."
            )
            st.caption(
                f"Agent: {reset_credentials['name']} · {reset_credentials['email']}"
            )
            st.code(reset_credentials["temporary_password"])

            if st.button(
                "I have copied the password",
                key="ack_agent_reset_password",
            ):
                st.session_state.pop("agent_reset_credentials", None)
                st.rerun()
        else:
            st.markdown("#### My Assigned Tickets")
            render_ticket_workspace()

st.divider()
st.markdown(
    '<div class="footer-note">TechStore Support · Access controlled by staff role</div>',
    unsafe_allow_html=True,
)