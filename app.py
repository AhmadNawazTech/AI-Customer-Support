import streamlit as st
from ticket_manager import create_ticket, is_valid_email

from chatbot import get_ai_response, create_chat_session
from database import create_database
from ticket_manager import create_ticket_table

# Initialize database
create_database()
create_ticket_table()

# Page configuration
st.set_page_config(
    page_title="TechStore AI Support",
    page_icon="💬",
    layout="centered"
)


st.title("💬 TechStore AI Customer Support")

st.caption(
    "Your virtual assistant for orders, payments, delivery, and returns."
)

st.info(
    "Hello! 👋 Welcome to TechStore. "
    "I'm your AI support assistant. "
    "How can I help you today?"
)


if st.button("➕ New Conversation"):
    st.session_state.messages = []
    st.session_state.pending_order_number = None
    st.session_state.chat_session = create_chat_session()
    st.rerun()

# Store chat messages during the session
if "messages" not in st.session_state:
    st.session_state.messages = []

if "pending_order_number" not in st.session_state:
    st.session_state.pending_order_number = None

if "chat_session" not in st.session_state:
    st.session_state.chat_session = create_chat_session()

# Display previous messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])


# Customer input
user_message = st.chat_input("How can I help you?")

if user_message:
    # Display customer message
    st.session_state.messages.append({
        "role": "user",
        "content": user_message
    })

    with st.chat_message("user"):
        st.write(user_message)

    # Generate AI response
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            answer, updated_order = get_ai_response(
            user_message,
            st.session_state.pending_order_number,
            st.session_state.chat_session
        )

            st.session_state.pending_order_number = updated_order

            st.write(answer)

    # Save AI response in session
    st.session_state.messages.append({
        "role": "assistant",
        "content": answer
    })

    st.rerun()


# Human support section
st.sidebar.title("Human Support")
st.sidebar.write("Need help from our support team?")

with st.sidebar.form("support_ticket_form"):

    name = st.text_input("Your Name")
    email = st.text_input("Your Email")
    issue = st.text_area("Describe Your Problem")

    submitted = st.form_submit_button("Create Support Ticket")

    if submitted:

        if not name.strip() or not email.strip() or not issue.strip():
            st.sidebar.error("All fields are required.")

        elif not is_valid_email(email.strip()):
            st.sidebar.error("Please enter a valid email address.")

        else:
            ticket_id = create_ticket(
                name.strip(),
                email.strip(),
                issue.strip()
            )

            st.sidebar.success(
                f"Ticket #{ticket_id} created successfully!"
            )