
import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

from order_tools import (
    check_order,
    get_tracking,
    get_shipping_policy,
)

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

model = os.getenv("GEMINI_MODEL")

if not model:
    raise ValueError("GEMINI_MODEL is missing from .env")


# Function declarations
check_order_declaration = types.FunctionDeclaration(
    name="check_order",
    description="Check an order's status after verifying the registered customer email.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "order_id": types.Schema(
                type=types.Type.INTEGER,
                description="Customer order number"
            ),
            "customer_email": types.Schema(
                type=types.Type.STRING,
                description="Email registered with the order"
            )
        },
        required=["order_id", "customer_email"]
    )
)

tracking_declaration = types.FunctionDeclaration(
    name="get_tracking",
    description="Get order tracking details after verifying the registered email.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "order_id": types.Schema(
                type=types.Type.INTEGER
            ),
            "customer_email": types.Schema(
                type=types.Type.STRING
            )
        },
        required=["order_id", "customer_email"]
    )
)

shipping_declaration = types.FunctionDeclaration(
    name="get_shipping_policy",
    description="Get TechStore delivery time and shipping fees.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={}
    )
)


# Register tools
tool = types.Tool(
    function_declarations=[
        check_order_declaration,
        tracking_declaration,
        shipping_declaration
    ]
)


# Connect Gemini functions to Python
available_functions = {
    "check_order": check_order,
    "get_tracking": get_tracking,
    "get_shipping_policy": get_shipping_policy
}


# Customer interaction
question = input("Customer: ")

contents = [question]

max_rounds = 5

for round_number in range(max_rounds):

    response = client.models.generate_content(
        model=model,
        contents=contents,
        config=types.GenerateContentConfig(
            tools=[tool],
            system_instruction=(
                "You are TechStore's customer support assistant. "
                "Use the provided tools for order information and "
                "shipping policies. Never invent order details. "
                "The backend verifies customer email addresses."
            )
        )
    )

    if not response.function_calls:
        print("\nTechStore Assistant:", response.text)
        break

    print(f"\nFunction calling round: {round_number + 1}")

    contents.append(response.candidates[0].content)

    function_response_parts = []

    for function_call in response.function_calls:

        print("\nFunction:", function_call.name)
        print("Arguments:", function_call.args)

        selected_function = available_functions.get(
            function_call.name
        )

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

    contents.append(
        types.Content(
            role="user",
            parts=function_response_parts
        )
    )

else:
    print("\nMaximum function-calling rounds reached.") 