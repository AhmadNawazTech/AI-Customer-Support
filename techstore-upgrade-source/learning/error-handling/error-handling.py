import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

question = input("Customer: ")

max_retries = 3

for attempt in range(max_retries):
    try:
        print("\nConnecting to Gemini...")

        response = client.models.generate_content(
            model=model,
            contents=question
        )

        print("\nGemini:", response.text)
        break

    except errors.APIError as error:
        print(f"\nAPI Error: {error}")

        if attempt < max_retries - 1:
            wait_time = 2 ** attempt
            print(f"Retrying in {wait_time} seconds...")
            time.sleep(wait_time)
        else:
            print("Maximum retries reached. Please try again later.")

    except Exception as error:
        print(f"\nUnexpected error: {error}")
        break