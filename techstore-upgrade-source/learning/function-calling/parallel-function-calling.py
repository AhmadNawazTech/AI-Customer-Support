import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")


# Function 1: Check order status
check_order_status = types.FunctionDeclaration(
    name="check_order_status",
    description="Check the status of a TechStore order.",
    parameters_json_schema={
        "type": "object",
        "properties": {
            "order_id": {
                "type": "integer",
                "description": "The customer's numeric order ID."
            }
        },
        "required": ["order_id"]
    }
)


# Function 2: Get return policy
get_return_policy = types.FunctionDeclaration(
    name="get_return_policy",
    description="Retrieve TechStore's return policy. Use when a customer asks about returns.",
    parameters_json_schema={
        "type": "object",
        "properties": {}
    }
)


# Make both functions available to Gemini
tool = types.Tool(
    function_declarations=[
        check_order_status,
        get_return_policy
    ]
)


# Ask Gemini to request both functions
response = client.models.generate_content(
    model=model,
    contents=(
        "Check my order number 5 and tell me the TechStore "
        "return policy. Use both available functions."
    ),
    config=types.GenerateContentConfig(
        tools=[tool],
        tool_config=types.ToolConfig(
            function_calling_config=types.FunctionCallingConfig(
                mode="ANY",
                allowed_function_names=["check_order_status"]
            )
        )
    )
)


# Display all requested function calls
function_calls = response.function_calls or []

if function_calls:
    print("Total function calls:", len(function_calls))

    for call in function_calls:
        print("\nFunction:", call.name)
        print("Arguments:", call.args)
else:
    print("No function calls returned.")
    print(response.text)


# Actual Python functions
def check_order(order_id):
    orders = {
        5: {
            "status": "Shipped",
            "tracking": "TRK1005"
        }
    }

    return orders.get(order_id, "Order not found.")


def get_return_policy():
    return (
        "Customers can return products within 7 days "
        "if unused and in original packaging."
    )


# Execute all requested functions
results = []

for call in function_calls:

    if call.name == "check_order_status":
        result = check_order(**call.args)

    elif call.name == "get_return_policy":
        result = get_return_policy()

    else:
        result = "Unknown function."

    results.append({
        "function": call.name,
        "result": result
    })


# Display results
print("\nFunction Execution Results")
print("--------------------------")

for item in results:
    print("\nFunction:", item["function"])
    print("Result:", item["result"])