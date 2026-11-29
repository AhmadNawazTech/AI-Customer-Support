import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

print("TechStore AI Streaming Assistant")
print("--------------------------------")

question = input("Customer: ")

print("\nGemini: ", end="", flush=True)

# Generate a streaming response
response = client.models.generate_content_stream(
    model=model,
    contents=question
)

# Display each generated chunk
for chunk in response:

    if chunk.text:
        print(chunk.text, end="", flush=True)

print("\n")