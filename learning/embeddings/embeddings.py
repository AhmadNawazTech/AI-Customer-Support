import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

embedding_model = "gemini-embedding-001"

text = "Where is my order?"

response = client.models.embed_content(
    model=embedding_model,
    contents=text,
    config=types.EmbedContentConfig(
        task_type="SEMANTIC_SIMILARITY"
    )
)

embedding = response.embeddings[0].values

print("Original Text:", text)
print("\nEmbedding generated successfully!")
print("Total dimensions:", len(embedding))

print("\nFirst 10 numerical values:")
print(embedding[:10])