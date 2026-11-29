import os
from typing import Any, cast
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

# Sample order database
orders = {
    5: {"status": "Shipped", "tracking": "TRK1005"},
    6: {"status": "Processing", "tracking": None},
}


# Function 1: Check order status
def check_order(order_id):
    if order_id not in orders:
        return {"error": "Order not found"}

    return {"order_id": order_id, "status": orders[order_id]["status"]}


# Function 2: Get tracking information
def get_tracking(order_id):
    if order_id not in orders:
        return {"error": "Order not found"}

    tracking = orders[order_id]["tracking"]

    if not tracking:
        return {"message": "Tracking is not available yet"}

    return {"order_id": order_id, "tracking_number": tracking}


# Function 3: Get shipping policy
def get_shipping_policy():
    return {
        "delivery_time": "3-5 business days",
        "shipping_fee": "Free for orders above Rs. 5,000",
        "standard_fee": "Rs. 200",
    }


# Define available functions for Gemini
check_order_declaration = types.FunctionDeclaration(
    name="check_order",
    description="Check the status of a customer's order.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "order_id": types.Schema(
                type=types.Type.INTEGER, description="The customer's order number"
            )
        },
        required=["order_id"],
    ),
)

tracking_declaration = types.FunctionDeclaration(
    name="get_tracking",
    description="Get the tracking number for a customer's order.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "order_id": types.Schema(
                type=types.Type.INTEGER, description="The customer's order number"
            )
        },
        required=["order_id"],
    ),
)

shipping_declaration = types.FunctionDeclaration(
    name="get_shipping_policy",
    description="Get the store's shipping policy.",
    parameters=types.Schema(type=types.Type.OBJECT, properties={}),
)

tool = types.Tool(
    function_declarations=[
        check_order_declaration,
        tracking_declaration,
        shipping_declaration,
    ]
)


# Connect Gemini tool names to Python functions
available_functions = {
    "check_order": check_order,
    "get_tracking": get_tracking,
    "get_shipping_policy": get_shipping_policy,
}


# Ask Gemini a question
question = input("Customer: ")

# Conversation history
contents = [question]

# Maximum function-calling rounds
max_rounds = 5

for round_number in range(max_rounds):

    response = client.models.generate_content(
        model=model,
        contents=contents,
        config=types.GenerateContentConfig(tools=[tool])
    )

    # Check whether Gemini requested functions
    if not response.function_calls:
        print("\nGemini:", response.text)
        break

    print(f"\nFunction calling round: {round_number + 1}")

    # Save Gemini's function-call response
    contents.append(response.candidates[0].content)

    function_response_parts = []

    # Execute requested functions
    for function_call in response.function_calls:

        print(f"\nFunction requested: {function_call.name}")
        print(f"Arguments: {function_call.args}")

        selected_function = available_functions.get(function_call.name)

        if selected_function:

            result = selected_function(
                **(function_call.args or {})
            )

        else:
            result = {"error": "Function not available"}

        print("Function result:", result)

        function_response_parts.append(
            types.Part.from_function_response(
                name=function_call.name,
                response={"result": result}
            )
        )

    # Add function results to conversation history
    contents.append(
        types.Content(
            role="user",
            parts=function_response_parts
        )
    )

else:
    print("\nMaximum function-calling rounds reached.")