import os
import json
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

question = input("Customer: ")

response = client.models.generate_content(
    model=model,
    contents=question,
    config=types.GenerateContentConfig(
        response_mime_type="application/json",
        response_schema={
            "type": "OBJECT",
            "properties": {
                "intent": {"type": "STRING"},
                "order_id": {"type": "INTEGER"},
                "requires_human_support": {"type": "BOOLEAN"},
                "message": {"type": "STRING"}
            },
            "required": [
                "intent",
                "order_id",
                "requires_human_support",
                "message"
            ]
        }
    )
)

data = json.loads(response.text)

print("\nGemini JSON Response:")
print(json.dumps(data, indent=4))

print("\nCustomer Intent:", data["intent"])
print("Order ID:", data["order_id"])
print("Human Support Required:", data["requires_human_support"])