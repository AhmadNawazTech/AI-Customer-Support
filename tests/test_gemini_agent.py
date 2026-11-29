
import os
from dotenv import load_dotenv
from google import genai

from gemini_tools import run_gemini_agent
from prompts import SYSTEM_PROMPT

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
model = os.getenv("GEMINI_MODEL")

client = genai.Client(api_key=api_key)

print("TechStore Gemini Agent Test")
print("---------------------------")

customer_message = input("Customer: ")

response = run_gemini_agent(
    client=client,
    model=model,
    user_message=customer_message,
    system_instruction=SYSTEM_PROMPT
)

print("\nGemini:", response)
