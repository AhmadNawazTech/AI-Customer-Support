
import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

create_ticket = types.FunctionDeclaration(
    name="create_support_ticket",

    description=(
        "Prepare a customer support ticket when a customer needs "
        "assistance from the TechStore support team."
    ),

    parameters_json_schema={
        "type": "object",

        "properties": {
            "category": {
                "type": "string",
                "enum": [
                    "delivery",
                    "payment",
                    "return",
                    "technical",
                    "other"
                ],
                "description": "The category of the customer's issue."
            },

            "priority": {
                "type": "string",
                "enum": ["low", "normal", "high"],
                "description": "The urgency of the customer's issue."
            },

            "description": {
                "type": "string",
                "description": "A short explanation of the customer's issue."
            }
        },

        "required": ["category", "priority", "description"]
    }
)

tool = types.Tool(
    function_declarations=[create_ticket]
)

response = client.models.generate_content(
    model=model,

    contents=(
        "My parcel has not arrived and it is already 5 days late. "
        "Please prepare a support ticket."
    ),

    config=types.GenerateContentConfig(
        tools=[tool],

        tool_config=types.ToolConfig(
            function_calling_config=types.FunctionCallingConfig(
                mode="ANY"
            )
        )
    )
)

function_calls = response.function_calls or []

if function_calls:
    for call in function_calls:
        print("Function:", call.name)
        print("Arguments:", call.args)
else:
    print("No function call returned.")
    print(response.text)