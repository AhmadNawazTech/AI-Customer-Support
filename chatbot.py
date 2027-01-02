"""TechStore chatbot orchestration using the Production RAG API."""

import logging
import re

from database import (
    create_database,
    get_order_by_email,
    save_conversation,
)
from rag_client import RAGClientError, ask_rag
from ticket_manager import escalate_to_human, is_valid_email


logger = logging.getLogger(__name__)


def extract_order_number(message):
    pattern = (
        r"\border\s*(?:number|no\.?|#)?\s*"
        r"(?:is\s*)?[:#-]?\s*(\d+)\b"
    )

    match = re.search(pattern, message, re.IGNORECASE)

    if match:
        return match.group(1)

    return None


def extract_email(message):
    pattern = r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"

    match = re.search(pattern, message)

    if match:
        return match.group(0).lower()

    return None


def is_new_customer_request(message):
    message = message.strip().lower()

    if message in ["hello", "hi", "hey", "help", "thanks"]:
        return True

    if "?" in message or len(message.split()) > 1:
        return True

    return False


def get_order_status(order_number, customer_email):
    order = get_order_by_email(order_number, customer_email)

    if not order:
        return (
            "I couldn't find an order matching those details. "
            "Please check your order number and email."
        )

    order_number, email, status, tracking_number, estimated_delivery = order

    status_messages = {
        "Processing": "Your order is being prepared.",
        "Shipped": "Your order has been dispatched and is on its way.",
        "Delivered": "Your order has been successfully delivered.",
    }

    status_description = status_messages.get(
        status,
        "Your order status has been updated.",
    )

    answer = (
        f"Order #{order_number}: {status}\n"
        f"{status_description}"
    )

    if tracking_number:
        answer += f"\nTracking number: {tracking_number}"

    if estimated_delivery:
        answer += f"\nEstimated delivery: {estimated_delivery}"

    return answer


def create_chat_session():
    """
    Compatibility function for the existing Streamlit application.

    The Production RAG API now manages model requests, so the customer
    application no longer needs its own Gemini chat session.
    """
    return None


def get_general_response(message):
    """Handle common conversational messages without a RAG request."""

    normalized_message = message.strip().lower()

    greetings = {
        "hi",
        "hello",
        "hey",
        "good morning",
        "good afternoon",
        "good evening",
    }

    thanks_messages = {
        "thanks",
        "thank you",
        "thank you so much",
    }

    if normalized_message in greetings:
        return (
            "Hello! Welcome to TechStore. "
            "How can I help you today?"
        )

    if normalized_message in thanks_messages:
        return (
            "You're welcome! Let me know if you need "
            "any further help with TechStore."
        )

    if normalized_message == "help":
        return (
            "I can help with TechStore orders, products, shipping, "
            "payment methods, returns, and warranty questions. "
            "You can also ask to speak with our support team."
        )

    return None


def get_ai_response(
    message,
    pending_order_number=None,
    chat_session=None,
):
    """
    Handle customer messages.

    Order verification remains local and database-based.
    General TechStore knowledge questions are sent to the RAG API.

    chat_session remains in the signature for compatibility with app.py.
    """

    try:
        # Handle an existing order verification request.
        if pending_order_number:

            normalized_message = message.strip().lower()

            cancel_commands = [
                "cancel",
                "cancel order lookup",
                "stop",
                "forget it",
                "never mind",
                "nevermind",
                "no thanks",
            ]

            if normalized_message in cancel_commands:
                answer = (
                    "Order verification cancelled. "
                    "How else can I help you?"
                )

                save_conversation(message, answer)
                return answer, None

            customer_email = extract_email(message)

            if not customer_email or not is_valid_email(customer_email):
                answer = (
                    f"I still have your order #{pending_order_number}. "
                    "Please provide the registered email address "
                    "to verify your order."
                )

                save_conversation(message, answer)
                return answer, pending_order_number

            # Verify the email against the order database.
            order = get_order_by_email(
                pending_order_number,
                customer_email,
            )

            if not order:
                answer = (
                    "The email address does not match this order. "
                    "Please try again with the correct email address."
                )

                save_conversation(message, answer)
                return answer, pending_order_number

            # Email verified: retrieve the actual order details.
            answer = get_order_status(
                pending_order_number,
                customer_email,
            )

            save_conversation(message, answer)

            # Clear pending verification after success.
            return answer, None

        # Detect an order number and begin identity verification.
        order_number = extract_order_number(message)

        if order_number:
            answer = (
                f"I can help check order #{order_number}. "
                "Please enter the email address you used "
                "when placing this order so I can verify the details."
            )

            save_conversation(message, answer)
            return answer, order_number

        # Respond to simple greetings and thanks locally.
        general_answer = get_general_response(message)

        if general_answer:
            save_conversation(message, general_answer)
            return general_answer, None

        # Send company knowledge questions to the Production RAG API.
        rag_result = ask_rag(message)

        status = rag_result.get("status")

        if status == "success":
            answer = rag_result["answer"]

        elif status == "blocked":
            answer = (
                "I can help with TechStore-related questions, "
                "including products, orders, shipping, payments, "
                "returns, and warranty."
            )

        elif status == "no_evidence":
            answer = (
                "I couldn't find verified information about that "
                "in TechStore's knowledge base. Please contact "
                "support@techstore.com or create a support ticket "
                "so our team can help."
            )

        else:
            answer = (
                "I'm sorry, but I couldn't process that request. "
                "Please try again."
            )

        # Preserve the existing conversation history in the database.
        save_conversation(message, answer)

        return answer, None

    except RAGClientError as error:
        # The RAG client provides safe, customer-facing error messages.
        logger.warning("The Production RAG API request failed.")

        answer = str(error)

        try:
            save_conversation(message, answer)
        except Exception:
            logger.exception("Could not save the RAG error response.")

        return answer, pending_order_number

    except Exception:
        logger.exception("Unexpected chatbot error.")

        return (
            "I'm sorry, but I'm temporarily unable to process "
            "your request. Please try again in a moment.",
            pending_order_number,
        )


if __name__ == "__main__":
    create_database()

    print("TechStore AI Customer Support")
    print("Type 'human support' to create a support ticket.")
    print("Type 'exit' to stop.")
    print("--------------------------------")

    pending_order_number = None

    while True:
        user_message = input("Customer: ").strip()

        if user_message.lower() == "exit":
            print("Support: Goodbye!")
            break

        if not user_message:
            continue

        # Preserve the existing human-support ticket workflow.
        if user_message.lower() in [
            "human support",
            "talk to human",
            "create ticket",
        ]:
            print("\nPlease provide your details.")

            name = input("Your name: ").strip()
            email = input("Your email: ").strip()
            issue = input("Describe your problem: ").strip()

            if not name or not email or not issue:
                print("Support: All fields are required.")
                continue

            if not is_valid_email(email):
                print("Support: Please enter a valid email address.")
                continue

            print("\nPlease confirm your support ticket:")

            print("Name:", name)
            print("Email:", email)
            print("Issue:", issue)

            confirmation = (
                input("Create this ticket? (yes/no): ")
                .lower()
                .strip()
            )

            if confirmation == "yes":
                ticket_message = escalate_to_human(
                    name,
                    email,
                    issue,
                )

                print("\nSupport:", ticket_message)
            else:
                print("\nSupport: Ticket creation cancelled.")

            print("--------------------------------")
            continue

        answer, pending_order_number = get_ai_response(
            user_message,
            pending_order_number,
        )

        print("Support:", answer)
        print("--------------------------------")
