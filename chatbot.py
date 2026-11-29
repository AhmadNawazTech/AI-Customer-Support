import re
import os

from gemini_tools import run_gemini_agent
from dotenv import load_dotenv
from google import genai
from google.genai import types

from database import (
    create_database,
    get_order_by_email,
    save_conversation,
)
from faq_service import search_faq
from prompts import SYSTEM_PROMPT
from ticket_manager import escalate_to_human, is_valid_email


def extract_order_number(message):
    pattern = r"\border\s*(?:number|no\.?|#)?\s*(?:is\s*)?[:#-]?\s*(\d+)\b"

    match = re.search(pattern, message, re.IGNORECASE)

    if match:
        return match.group(1)

    return None

def is_new_customer_request(message):
    message = message.strip().lower()

    # Common greetings and new requests
    if message in ["hello", "hi", "hey", "help", "thanks"]:
        return True

    # Questions or messages containing multiple words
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
        "Delivered": "Your order has been successfully delivered."
    }

    status_description = status_messages.get(
        status,
        "Your order status has been updated."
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


load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL")

if not API_KEY or not MODEL:
    raise ValueError("Gemini API key or model is missing from .env")

client = genai.Client(api_key=API_KEY)


def create_chat_session():
    return client.chats.create(
        model=MODEL,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT
        )
    )

chat = create_chat_session()


def get_ai_response(
    message,
    pending_order_number=None,
    chat_session=None
):

    try:
                # Verify email if an order is pending
        if pending_order_number:

            normalized_message = message.strip().lower()

            # Cancel order verification
            cancel_commands = [
                "cancel",
                "cancel order lookup",
                "stop",
                "forget it",
                "never mind",
                "nevermind",
                "no thanks"
            ]

            if normalized_message in cancel_commands:
                answer = (
                    "Order verification cancelled. "
                    "How else can I help you?"
                )
                save_conversation(message, answer)
                return answer, None

            customer_email = message.strip()

            # Check whether the customer wants to ask something else
            if not is_valid_email(customer_email):

                if is_new_customer_request(message):
                    # Leave order verification and process new request
                    pending_order_number = None

                else:
                    answer = "Please enter a valid email address."
                    save_conversation(message, answer)
                    return answer, pending_order_number

            else:
                # Verify customer email against database
                order = get_order_by_email(
                    pending_order_number,
                    customer_email
                )

                if not order:
                    answer = (
                        "The email address does not match this order. "
                        "Please try again with the correct email address."
                    )
                    save_conversation(message, answer)
                    return answer, pending_order_number

                # Email verified successfully
                verified_order_message = (
                    "The customer has successfully verified their identity "
                    "using the registered email.\n"
                    f"Order number: {pending_order_number}\n"
                    f"Customer email: {customer_email}\n"
                    "Retrieve both the order status and tracking information. "
                    "Call check_order and get_tracking using the verified "
                    "order number and customer email. "
                    "Use only backend results. Do not invent details."
                )

                answer = run_gemini_agent(
                    client=client,
                    model=MODEL,
                    user_message=verified_order_message,
                    system_instruction=SYSTEM_PROMPT
                )

                save_conversation(message, answer)
                return answer, None

        # Detect order number
        order_number = extract_order_number(message)

        if order_number:
            answer = (
                f"I found order number #{order_number}. "
                "Please enter the email address associated "
                "with this order to verify your identity."
            )

            save_conversation(message, answer)
            return answer, order_number

        # Search company FAQs using semantic search
        faq_result = search_faq(message)

        if faq_result:
            answer = faq_result["answer"]

        else:
            active_chat = chat_session or chat

            response = active_chat.send_message(
                f"""
                Customer question: {message}

                No matching company FAQ was found.

                Do not invent company policies, prices,
                order details, or other company information.

                If necessary, ask the customer for more details.
                """
            )

            answer = response.text

        save_conversation(message, answer)
        return answer, None

    except Exception as error:
        print("AI Error:", error)

        return (
            "I'm sorry, but I'm temporarily unable to process "
            "your request. Please try again in a moment.",
            pending_order_number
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

        # Check whether customer requests human support
        if user_message.lower() in ["human support", "talk to human", "create ticket"]:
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

            confirmation = input("Create this ticket? (yes/no): ").lower().strip()

            if confirmation == "yes":
                ticket_message = escalate_to_human(name, email, issue)

                print("\nSupport:", ticket_message)
            else:
                print("\nSupport: Ticket creation cancelled.")
            print("--------------------------------")
            continue

        answer, pending_order_number = get_ai_response(
            user_message,
            pending_order_number
        )

        print("Support:", answer)
        print("--------------------------------")