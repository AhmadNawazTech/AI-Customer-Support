import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")


# 1. Define the function schema
check_order_status = types.FunctionDeclaration(
    name="check_order_status",
    description="Check the status of an existing TechStore order.",
    parameters_json_schema={
        "type": "object",
        "properties": {
            "order_id": {
                "type": "integer",
                "description": "The numeric TechStore order ID."
            }
        },
        "required": ["order_id"]
    }
)

tool = types.Tool(
    function_declarations=[check_order_status]
)


# 2. Create a Python validation function
def validate_arguments(arguments):
    allowed_fields = {"order_id"}
    if set(arguments.keys()) != allowed_fields:
        raise ValueError("Invalid or missing fields.")
    order_id = arguments["order_id"]
    if type(order_id) is not int:
        raise ValueError("Order ID must be an integer.")
    return True


# 3. Create the actual Python function
def check_order(order_id):

    # Demonstration data, not a live database lookup
    orders = {
        5: {
            "status": "Shipped",
            "tracking": "TRK1005"
        }
    }

    return orders.get(order_id, "Order not found.")


# 4. Ask Gemini to call the function
response = client.models.generate_content(
    model=model,
    contents="Please check the status of my order number 5.",
    config=types.GenerateContentConfig(
        tools=[tool],
        tool_config=types.ToolConfig(
            function_calling_config=types.FunctionCallingConfig(
                mode="ANY"
            )
        )
    )
)


# 5. Validate and execute Gemini's function call
function_calls = response.function_calls or []

if not function_calls:
    print("No function call returned.")
else:
    for call in function_calls:

        print("Function requested:", call.name)
        print("Arguments received:", call.args)

        if call.name == "check_order_status":

            try:
                validate_arguments(call.args)
                print("Validation successful!")
                result = check_order(**call.args)
                print("Function result:", result)

            except ValueError as error:
                print("Validation failed:", error)