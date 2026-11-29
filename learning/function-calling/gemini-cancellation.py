import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")


# Sample order database
orders = {
    5: {
        "status": "Processing",
        "email": "ahmad@gmail.com"
    },
    6: {
        "status": "Shipped",
        "email": "ali@gmail.com"
    }
}


# Function 1: Check order
def check_order(order_id):

    if not isinstance(order_id, int) or isinstance(order_id, bool):
        return {"error": "Invalid order ID"}

    if order_id <= 0:
        return {"error": "Order ID must be positive"}

    if order_id not in orders:
        return {"error": "Order not found"}

    return {
        "order_id": order_id,
        "status": orders[order_id]["status"]
    }


# Function 2: Cancel order
def cancel_order(order_id, customer_email):

    if order_id not in orders:
        return {"error": "Order not found"}

    order = orders[order_id]

    if customer_email.strip().lower() != order["email"].lower():
        return {"error": "Unauthorized customer"}

    if order["status"] != "Processing":
        return {"error": "Only processing orders can be cancelled"}

    order["status"] = "Cancelled"

    return {
        "success": True,
        "order_id": order_id,
        "status": "Cancelled"
    }


# Declare the function for Gemini
check_order_declaration = types.FunctionDeclaration(
    name="check_order",
    description="Check the status of a customer's order before cancellation.",
    parameters=types.Schema(
        type="OBJECT",
        properties={
            "order_id": types.Schema(
                type="INTEGER",
                description="The customer's order number"
            )
        },
        required=["order_id"]
    )
)

tool = types.Tool(
    function_declarations=[check_order_declaration]
)


# Customer conversation
print("TechStore AI Cancellation Assistant")
print("-----------------------------------")

question = input("Customer: ")

response = client.models.generate_content(
    model=model,
    contents=question,
    config=types.GenerateContentConfig(
        tools=[tool],
        system_instruction=(
            "You are a TechStore customer support assistant. "
            "When a customer requests order cancellation, use "
            "check_order to verify the order. Never claim an order "
            "has been cancelled. Cancellation requires separate "
            "customer verification and explicit confirmation."
        )
    )
)


# Process Gemini's function call
if not response.function_calls:

    print("\nGemini:", response.text)

else:

    function_response_parts = []
    requested_order_id = None

    for function_call in response.function_calls:

        print("\nFunction requested:", function_call.name)
        print("Arguments:", function_call.args)

        if function_call.name == "check_order":

            requested_order_id = (function_call.args or {}).get("order_id")

            result = check_order(requested_order_id)

        else:
            result = {"error": "Unknown function"}

        print("Function result:", result)

        function_response_parts.append(
            types.Part.from_function_response(
                name=function_call.name,
                response={"result": result}
            )
        )

    # Return the function result to Gemini
    final_response = client.models.generate_content(
        model=model,
        contents=[
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=question)]
            ),
            response.candidates[0].content,
            types.Content(
                role="user",
                parts=function_response_parts
            )
        ],
        config=types.GenerateContentConfig(
            tools=[tool],
            system_instruction=(
                "Explain the order status using the function result. "
                "Never claim cancellation has happened. "
                "Tell the customer that cancellation requires "
                "verification and confirmation."
            )
        )
    )

    print("\nGemini:", final_response.text)

    # Backend independently verifies the order
    if (
        isinstance(requested_order_id, int)
        and not isinstance(requested_order_id, bool)
        and requested_order_id in orders
    ):

        order = orders[requested_order_id]

        if order["status"] == "Processing":

            customer_email = input("\nEnter your registered email: ")

            if customer_email.strip().lower() != order["email"].lower():

                print("\nSupport: Email verification failed.")

            else:

                print("\nSupport: Your order is eligible for cancellation.")

                confirmation = input(
                    "Are you sure you want to cancel? (yes/no): "
                )

                if confirmation.strip().lower() == "yes":

                    result = cancel_order(
                        requested_order_id,
                        customer_email
                    )

                    print("\nCancellation result:", result)

                else:
                    print("\nSupport: Cancellation aborted.")

        else:
            print("\nSupport: This order cannot be cancelled.")

    else:
        print("\nSupport: Please check your order number.")