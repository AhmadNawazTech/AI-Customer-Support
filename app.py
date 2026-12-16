import logging

import streamlit as st

from ticket_manager import (
    create_ticket,
    is_valid_email,
    create_ticket_table,
)
from chatbot import get_ai_response, create_chat_session
from database import create_database


# --------------------------------------------------
# APP CONFIGURATION
# --------------------------------------------------
st.set_page_config(
    page_title="TechStore AI Customer Support",
    page_icon="💬",
    layout="wide",
    initial_sidebar_state="expanded",
)

logger = logging.getLogger(__name__)


# --------------------------------------------------
# INITIALIZE DATABASE AND SESSION STATE
# --------------------------------------------------
create_database()
create_ticket_table()

if "messages" not in st.session_state:
    st.session_state.messages = []

if "pending_order_number" not in st.session_state:
    st.session_state.pending_order_number = None

if "chat_session" not in st.session_state:
    st.session_state.chat_session = create_chat_session()

if "prompt_to_send" not in st.session_state:
    st.session_state.prompt_to_send = None


# --------------------------------------------------
# CUSTOM STYLING
# --------------------------------------------------
st.markdown(
    """
    <style>
        .stApp {
            background-color: #0b0f17;
        }

        .block-container {
            max-width: 980px;
            padding-top: 1.5rem;
            padding-bottom: 6rem;
        }

        #MainMenu, footer {
            visibility: hidden;
        }

        .app-header {
            text-align: center;
            padding: 1.4rem 0 1.8rem;
            margin-bottom: 1rem;
        }

        .app-header .app-icon {
            font-size: 2.5rem;
            line-height: 1.2;
            margin-bottom: 0.5rem;
        }

        .app-header h1 {
            color: #f8fafc;
            font-size: clamp(1.7rem, 4vw, 2.35rem);
            font-weight: 700;
            letter-spacing: -0.04em;
            margin: 0;
        }

        .app-header p {
            color: #9ca3af;
            font-size: 0.95rem;
            margin-top: 0.65rem;
        }

        .status-pill {
            display: inline-block;
            margin-top: 0.6rem;
            padding: 0.35rem 0.75rem;
            color: #86efac;
            background: rgba(34, 197, 94, 0.10);
            border: 1px solid rgba(34, 197, 94, 0.25);
            border-radius: 999px;
            font-size: 0.78rem;
        }

        .welcome-panel {
            text-align: center;
            padding: 2.3rem 1rem 1.4rem;
        }

        .welcome-panel .welcome-icon {
            font-size: 2.8rem;
            margin-bottom: 0.5rem;
        }

        .welcome-panel h2 {
            color: #f8fafc;
            font-size: 1.55rem;
            margin: 0 0 0.45rem;
        }

        .welcome-panel p {
            color: #9ca3af;
            font-size: 0.92rem;
            margin: 0;
        }

        .suggestion-card {
            min-height: 88px;
            padding: 0.95rem 1rem;
            margin-bottom: 0.75rem;
            background: #141b27;
            border: 1px solid #273244;
            border-radius: 12px;
        }

        .suggestion-card strong {
            display: block;
            color: #e5e7eb;
            margin-bottom: 0.3rem;
            font-size: 0.9rem;
        }

        .suggestion-card span {
            color: #9ca3af;
            font-size: 0.8rem;
        }

        [data-testid="stChatMessage"] {
            background: #141b27;
            border: 1px solid #273244;
            border-radius: 14px;
            padding: 0.85rem 1rem;
            margin-bottom: 0.85rem;
        }

        [data-testid="stChatInput"] {
            border: 1px solid #374151;
            border-radius: 16px;
            background: #151b26;
        }

        [data-testid="stSidebar"] {
            background: #101621;
            border-right: 1px solid #263244;
        }

        [data-testid="stSidebar"] h1,
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3 {
            color: #f8fafc;
        }

        .sidebar-note {
            padding: 0.9rem;
            background: #172131;
            border: 1px solid #2b3a50;
            border-radius: 10px;
            color: #cbd5e1;
            font-size: 0.85rem;
            line-height: 1.5;
            margin-bottom: 1rem;
        }

        @media (max-width: 768px) {
            .block-container {
                padding: 1rem 0.75rem 5.5rem;
            }

            .app-header {
                padding: 0.8rem 0 1.2rem;
            }

            .welcome-panel {
                padding: 1.5rem 0.4rem 1rem;
            }
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# --------------------------------------------------
# SIDEBAR: HUMAN SUPPORT
# --------------------------------------------------
with st.sidebar:
    st.title("🎧 Human Support")
    st.markdown(
        """
        <div class="sidebar-note">
            Need help from our support team? Submit a ticket and our team
            can follow up with you.
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button("＋ New conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.pending_order_number = None
        st.session_state.chat_session = create_chat_session()
        st.session_state.prompt_to_send = None
        st.rerun()

    st.divider()
    st.subheader("🎫 Create a support ticket")

    with st.form("support_ticket_form", clear_on_submit=True):
        name = st.text_input("Your name", placeholder="Enter your name")
        email = st.text_input("Your email", placeholder="you@example.com")
        issue = st.text_area(
            "Describe your problem",
            placeholder="Tell us how we can help...",
            height=120,
        )
        submitted = st.form_submit_button(
            "Submit support ticket",
            use_container_width=True,
        )

    if submitted:
        if not name.strip() or not email.strip() or not issue.strip():
            st.error("Please complete all fields.")
        elif not is_valid_email(email.strip()):
            st.error("Please enter a valid email address.")
        else:
            try:
                ticket_id = create_ticket(
                    name.strip(),
                    email.strip(),
                    issue.strip(),
                )
                st.success(f"Support ticket #{ticket_id} created successfully.")
            except Exception:
                logger.exception("Could not create support ticket")
                st.error("We couldn't create your ticket. Please try again.")

    st.divider()
    st.caption("TechStore AI Customer Support")


# --------------------------------------------------
# MAIN HEADER
# --------------------------------------------------
# st.markdown(
#     """
#     <div class="app-header">
#         <div class="app-icon">💬</div>
#         <h1>TechStore AI Customer Support</h1>
#         <p>Ask about orders, payments, delivery, returns, and more.</p>
#         <div class="status-pill">● AI assistant available</div>
#     </div>
#     """,
#     unsafe_allow_html=True,
# )


# --------------------------------------------------
# WELCOME SCREEN AND SUGGESTED PROMPTS
# --------------------------------------------------
if not st.session_state.messages:
    st.markdown(
        """
        <div class="welcome-panel">
            <div class="welcome-icon">👋</div>
            <h2>How can I help you today?</h2>
            <p>Choose a topic below or type your question in the message box.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns(2)

    with col1:
        st.markdown(
            """
            <div class="suggestion-card">
                <strong>📦 Track an order</strong>
                <span>Get help checking an order's status.</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Ask about delivery", key="suggest_delivery", use_container_width=True):
            st.session_state.prompt_to_send = "How long does delivery take?"
            st.rerun()

    with col2:
        st.markdown(
            """
            <div class="suggestion-card">
                <strong>↩️ Returns and refunds</strong>
                <span>Learn about the store's return policy.</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Ask about returns", key="suggest_returns", use_container_width=True):
            st.session_state.prompt_to_send = "What is your return policy?"
            st.rerun()


# --------------------------------------------------
# DISPLAY EXISTING CONVERSATION
# --------------------------------------------------
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])


# --------------------------------------------------
# CHAT INPUT: STREAMLIT PINS THIS AT THE BOTTOM
# --------------------------------------------------
user_message = st.chat_input(
    "Message TechStore AI...",
    key="customer_chat_input",
)

# Use a suggested prompt when a suggestion button was clicked.
if user_message is None and st.session_state.prompt_to_send:
    user_message = st.session_state.prompt_to_send
    st.session_state.prompt_to_send = None


# --------------------------------------------------
# PROCESS USER MESSAGE AND GENERATE AI RESPONSE
# --------------------------------------------------
if user_message and user_message.strip():
    user_message = user_message.strip()

    st.session_state.messages.append(
        {"role": "user", "content": user_message}
    )

    with st.chat_message("user"):
        st.markdown(user_message)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                answer, updated_order = get_ai_response(
                    user_message,
                    st.session_state.pending_order_number,
                    st.session_state.chat_session,
                )

                st.session_state.pending_order_number = updated_order
                answer = str(answer) if answer is not None else "Sorry, I couldn't generate a response. Please try again."
                st.markdown(answer)

                st.session_state.messages.append(
                    {"role": "assistant", "content": answer}
                )

            except Exception:
                logger.exception("AI response generation failed")
                error_message = (
                    "Sorry, something went wrong while processing your message. "
                    "Please try again."
                )
                st.error(error_message)
                st.session_state.messages.append(
                    {"role": "assistant", "content": error_message}
                )