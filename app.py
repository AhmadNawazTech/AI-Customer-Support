
import streamlit as st

from ticket_manager import create_ticket, is_valid_email, create_ticket_table
from chatbot import get_ai_response, create_chat_session
from database import create_database


# Page configuration
st.set_page_config(
    page_title="TechStore AI Support",
    page_icon="💬",
    layout="wide",
    initial_sidebar_state="expanded"
)


# Initialize database
create_database()
create_ticket_table()


# Custom responsive styling
st.markdown("""
<style>
    /* Main application */
    .block-container {
        max-width: 1100px;
        padding: 2rem 2rem 3rem 2rem;
    }

    /* Header */
    .app-header {
        background: linear-gradient(135deg, #111827, #1e3a5f);
        padding: 28px 24px;
        border-radius: 16px;
        margin-bottom: 20px;
        text-align: center;
        border: 1px solid #334155;
    }

    .app-header h1 {
        color: #ffffff;
        font-size: clamp(22px, 4vw, 34px);
        font-weight: 700;
        margin: 0;
    }

    .app-header p {
        color: #cbd5e1;
        font-size: 15px;
        margin: 10px 0 0 0;
    }

    /* Welcome message */
    .welcome-box {
        background: rgba(37, 99, 235, 0.08);
        border: 1px solid rgba(59, 130, 246, 0.3);
        border-radius: 12px;
        padding: 15px 18px;
        margin-bottom: 20px;
    }

    /* Buttons */
    .stButton button,
    .stFormSubmitButton button {
        border-radius: 9px;
        font-weight: 600;
        min-height: 42px;
    }

    /* Chat messages */
    [data-testid="stChatMessage"] {
        border-radius: 12px;
        padding: 12px;
    }

    /* Chat input */
    [data-testid="stChatInput"] {
        padding-top: 10px;
    }

    /* Sidebar */
    [data-testid="stSidebar"] {
        border-right: 1px solid rgba(128, 128, 128, 0.2);
    }

    /* Mobile responsive */
    @media (max-width: 768px) {
        .block-container {
            padding: 1rem 0.8rem 2rem 0.8rem;
        }

        .app-header {
            padding: 22px 12px;
            border-radius: 12px;
        }

        .app-header p {
            font-size: 13px;
        }

        [data-testid="stChatMessage"] {
            padding: 8px;
        }
    }

    @media (max-width: 480px) {
        .block-container {
            padding: 0.8rem 0.5rem 1.5rem 0.5rem;
        }

        .app-header {
            padding: 18px 8px;
        }
    }
</style>
""", unsafe_allow_html=True)


# Professional chatbot header
st.markdown("""
<div class="app-header">
    <h1>💬 TechStore AI Customer Support</h1>
    <p>Your intelligent assistant for orders, payments, delivery, and returns.</p>
</div>
""", unsafe_allow_html=True)


# Welcome message
st.markdown("""
<div class="welcome-box">
    👋 <b>Welcome to TechStore!</b><br>
    I'm your AI support assistant. How can I help you today?
</div>
""", unsafe_allow_html=True)


# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []

if "pending_order_number" not in st.session_state:
    st.session_state.pending_order_number = None

if "chat_session" not in st.session_state:
    st.session_state.chat_session = create_chat_session()


# New conversation
if st.button("➕ New Conversation", use_container_width=True):
    st.session_state.messages = []
    st.session_state.pending_order_number = None
    st.session_state.chat_session = create_chat_session()
    st.rerun()


# Display chat history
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

    # Save AI response
    st.session_state.messages.append({
        "role": "assistant",
        "content": answer
    })

    st.rerun()


# Human support sidebar
with st.sidebar:

    st.title("🎧 Human Support")

    st.write(
        "Need help from our support team? "
        "Create a support ticket below."
    )

    st.divider()

    with st.form("support_ticket_form"):

        name = st.text_input("Your Name")

        email = st.text_input("Your Email")

        issue = st.text_area(
            "Describe Your Problem",
            height=120
        )

        submitted = st.form_submit_button(
            "Create Support Ticket",
            use_container_width=True
        )

        if submitted:

            if not name.strip() or not email.strip() or not issue.strip():
                st.error("All fields are required.")

            elif not is_valid_email(email.strip()):
                st.error("Please enter a valid email address.")

            else:
                ticket_id = create_ticket(
                    name.strip(),
                    email.strip(),
                    issue.strip()
                )

                st.success(
                    f"Ticket #{ticket_id} created successfully!"
                )