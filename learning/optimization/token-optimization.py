import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

system_instruction = """
You are TechStore's customer support assistant.

Answer customer questions clearly and briefly.
Use simple English.
Do not invent company policies.
"""

question = input("Customer: ")

response = client.models.generate_content(
    model=model,
    contents=question,
    config=types.GenerateContentConfig(
        system_instruction=system_instruction,
        max_output_tokens=500,
        temperature=0.2
    )
)

print("\nGemini:", response.text)

if response.usage_metadata:
    print("\nToken Usage:")
    print("Prompt tokens:", response.usage_metadata.prompt_token_count)
    print("Response tokens:", response.usage_metadata.candidates_token_count)
    print("Total tokens:", response.usage_metadata.total_token_count)