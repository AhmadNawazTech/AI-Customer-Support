import math
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

model = "gemini-embedding-001"

# Convert text into an embedding
def get_embedding(text):
    response = client.models.embed_content(
        model=model,
        contents=text,
        config=types.EmbedContentConfig(
            task_type="SEMANTIC_SIMILARITY"
        )
    )

    return response.embeddings[0].values


# Calculate cosine similarity
def cosine_similarity(vector_a, vector_b):
    dot_product = sum(
        a * b for a, b in zip(vector_a, vector_b)
    )

    magnitude_a = math.sqrt(sum(a * a for a in vector_a))
    magnitude_b = math.sqrt(sum(b * b for b in vector_b))

    return dot_product / (magnitude_a * magnitude_b)


# Stored customer questions
stored_questions = [
    "Where is my order?",
    "How can I reset my password?",
    "When will my shipment arrive?",
    "What payment methods do you accept?"
]

# New customer question
customer_question = "I haven't received my package"

print("Generating customer question embedding...")
query_embedding = get_embedding(customer_question)

results = []

for question in stored_questions:
    question_embedding = get_embedding(question)

    similarity = cosine_similarity(
        query_embedding,
        question_embedding
    )

    results.append((question, similarity))

# Sort by highest similarity
results.sort(key=lambda item: item[1], reverse=True)

print("\nCustomer Question:", customer_question)
print("\nSimilarity Results:")

for question, score in results:
    print(f"{score:.4f} - {question}")

print("\nBest Match:", results[0][0])