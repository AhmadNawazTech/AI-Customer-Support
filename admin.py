import streamlit as st
import os
import secrets

from dotenv import load_dotenv

from database import get_conversations
from ticket_manager import get_tickets, update_ticket_status

load_dotenv()

st.set_page_config(
    page_title="TechStore Admin Dashboard",
    page_icon="📊",
    layout="wide"
)

# Admin authentication
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD")

if not ADMIN_PASSWORD:
    st.error("Admin password is not configured.")
    st.stop()

if "admin_authenticated" not in st.session_state:
    st.session_state.admin_authenticated = False

if not st.session_state.admin_authenticated:

    st.title("🔐 Admin Login")

    with st.form("admin_login_form"):

        password = st.text_input(
            "Admin Password",
            type="password"
        )

        submitted = st.form_submit_button("Login")

        if submitted:

            if secrets.compare_digest(password, ADMIN_PASSWORD):
                st.session_state.admin_authenticated = True
                st.rerun()

            else:
                st.error("Incorrect password.")

    st.stop()

# Logout button
if st.sidebar.button("Logout"):
    st.session_state.admin_authenticated = False
    st.rerun()

st.title("📊 TechStore Admin Dashboard")

# Dashboard statistics
conversations = get_conversations()
tickets = get_tickets()

open_tickets = sum(
    1 for ticket in tickets if ticket[4] == "Open"
)

col1, col2, col3 = st.columns(3)

col1.metric("Total Conversations", len(conversations))
col2.metric("Total Tickets", len(tickets))
col3.metric("Open Tickets", open_tickets)

st.divider()


# Customer conversations
st.header("Customer Conversations")

search = st.text_input(
    "Search conversations",
    placeholder="Search customer messages..."
)

filtered_conversations = [
    conversation for conversation in conversations
    if search.lower() in conversation[1].lower()
]

if filtered_conversations:

    for conversation in filtered_conversations:

        with st.expander(f"Conversation #{conversation[0]}"):

            st.write("**Customer:**", conversation[1])
            st.write("**AI Response:**", conversation[2])
            st.caption(f"Date: {conversation[3]}")

else:
    st.info("No matching conversations found.")



# Support tickets
st.header("Support Tickets")

status_filter = st.selectbox(
    "Filter tickets by status",
    ["All", "Open", "In Progress", "Resolved"]
)

if status_filter == "All":
    filtered_tickets = tickets
else:
    filtered_tickets = [
        ticket for ticket in tickets
        if ticket[4] == status_filter
    ]

if filtered_tickets:

    for ticket in filtered_tickets:

        with st.expander(f"Ticket #{ticket[0]} - {ticket[1]}"):

            st.write("**Customer:**", ticket[1])
            st.write("**Email:**", ticket[2])
            st.write("**Issue:**", ticket[3])
            st.write("**Current Status:**", ticket[4])
            st.caption(f"Created: {ticket[5]}")

            new_status = st.selectbox(
                "Update Status",
                ["Open", "In Progress", "Resolved"],
                index=["Open", "In Progress", "Resolved"].index(ticket[4]),
                key=f"status_{ticket[0]}"
            )

            if st.button("Save Status", key=f"save_{ticket[0]}"):
                update_ticket_status(ticket[0], new_status)
                st.success("Ticket status updated!")
                st.rerun()

else:
    st.info("No tickets found for this status.")