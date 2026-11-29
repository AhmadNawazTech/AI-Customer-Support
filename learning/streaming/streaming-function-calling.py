import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")


# Define function
check_order = types.FunctionDeclaration(
    name="check_order_status",
    description="Check the status of a TechStore order.",
    parameters_json_schema={
        "type": "object",
        "properties": {
            "order_id": {
                "type": "integer",
                "description": "The customer's order ID."
            }
        },
        "required": ["order_id"]
    }
)

tool = types.Tool(function_declarations=[check_order])


# Stream Gemini's response
stream = client.models.generate_content_stream(
    model=model,
    contents="Check the status of my order number 5.",
    config=types.GenerateContentConfig(
        tools=[tool],
        tool_config=types.ToolConfig(
            function_calling_config=types.FunctionCallingConfig(
                mode="ANY"
            )
        )
    )
)

function_calls = []

for chunk in stream:

    # Collect any function calls received
    if chunk.function_calls:
        function_calls.extend(chunk.function_calls)

# Execute only after collecting the completed response
print("\nCompleted Function Calls")
print("------------------------")

for call in function_calls:
    print("Function:", call.name)
    print("Arguments:", call.args)