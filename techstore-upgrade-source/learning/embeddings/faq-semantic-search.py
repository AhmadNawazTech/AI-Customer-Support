import os
import math
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

model = "gemini-embedding-001"

# TechStore FAQ database
faqs = [
    {
        "question": "What is your delivery policy?",
        "answer": "Delivery takes 3-5 business days. Shipping is free on orders above Rs. 5,000. Otherwise, shipping costs Rs. 200."
    },
    {
        "question": "What is your return policy?",
        "answer": "Customers can return products within 7 days if they are unused and in their original packaging."
    },
    {
        "question": "Which payment methods do you accept?",
        "answer": "We accept Cash on Delivery and bank transfers."
    },
    {
        "question": "How can I contact customer support?",
        "answer": "You can contact our support team at support@techstore.com."
    },
    {
        "question": "How can I track my order?",
        "answer": "You can check your order status using your order number through our customer support system."
    }
]


# Generate document embedding
def get_document_embedding(faq):
    document = (
        f"Question: {faq['question']}\n"
        f"Answer: {faq['answer']}"
    )

    response = client.models.embed_content(
        model=model,
        contents=document,
        config=types.EmbedContentConfig(
            task_type="RETRIEVAL_DOCUMENT"
        )
    )

    return response.embeddings[0].values


# Generate customer query embedding
def get_query_embedding(question):
    response = client.models.embed_content(
        model=model,
        contents=question,
        config=types.EmbedContentConfig(
            task_type="RETRIEVAL_QUERY"
        )
    )

    return response.embeddings[0].values


# Cosine similarity
def cosine_similarity(a, b):
    dot_product = sum(x * y for x, y in zip(a, b))

    magnitude_a = math.sqrt(sum(x * x for x in a))
    magnitude_b = math.sqrt(sum(y * y for y in b))

    if magnitude_a == 0 or magnitude_b == 0:
        return 0.0

    return dot_product / (magnitude_a * magnitude_b)


# Prepare FAQ database
print("Preparing TechStore FAQ database...")

for faq in faqs:
    faq["embedding"] = get_document_embedding(faq)

print("FAQ database ready!")


# Search function
def search_faq(customer_question):
    query_embedding = get_query_embedding(customer_question)

    results = []

    for faq in faqs:
        score = cosine_similarity(
            query_embedding,
            faq["embedding"]
        )

        results.append((faq, score))

    results.sort(
        key=lambda item: item[1],
        reverse=True
    )

    return results


# Customer interaction
print("\nTechStore Semantic FAQ Assistant")
print("--------------------------------")

question = input("Customer: ")

results = search_faq(question)

# Calculate the difference between the top two results
best_score = results[0][1]
second_score = results[1][1]

margin = best_score - second_score

print(f"\nTop-two score margin: {margin:.4f}")

print("\nSimilarity Results:")

for faq, score in results:
    print(f"{score:.4f} - {faq['question']}")

best_faq, best_score = results[0]
second_score = results[1][1]

margin = best_score - second_score

SIMILARITY_THRESHOLD = 0.66
MARGIN_THRESHOLD = 0.008

print("\nBest Matching FAQ:")

if best_score >= SIMILARITY_THRESHOLD and margin >= MARGIN_THRESHOLD:

    print("Question:", best_faq["question"])
    print("Answer:", best_faq["answer"])
    print(f"Similarity Score: {best_score:.4f}")
    print(f"Margin: {margin:.4f}")

else:
    print("No sufficiently reliable FAQ match found.")
    print("Please rephrase your question or contact support.")
    print(f"Similarity Score: {best_score:.4f}")
    print(f"Margin: {margin:.4f}")