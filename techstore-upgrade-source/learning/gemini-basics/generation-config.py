import os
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
        temperature=1.0,
        max_output_tokens=800,
        top_p=0.8,
        top_k=20
    )
)

print("\nGemini:")
print(response.text)