import json
import os
from functools import lru_cache

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

EMBEDDING_MODEL = "gemini-embedding-001"
SIMILARITY_THRESHOLD = 0.66


def load_faqs():
    with open("data/faqs.json", "r", encoding="utf-8") as file:
        return json.load(file)


def get_embedding(text, task_type):
    response = client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=text,
        config=types.EmbedContentConfig(
            task_type=task_type
        )
    )

    return response.embeddings[0].values


def cosine_similarity(vector_a, vector_b):
    dot_product = sum(a * b for a, b in zip(vector_a, vector_b))

    magnitude_a = sum(a * a for a in vector_a) ** 0.5
    magnitude_b = sum(b * b for b in vector_b) ** 0.5

    if magnitude_a == 0 or magnitude_b == 0:
        return 0.0

    return dot_product / (magnitude_a * magnitude_b)


@lru_cache(maxsize=1)
def get_faq_index():
    faqs = load_faqs()
    faq_index = []

    for faq in faqs:
        embedding = get_embedding(
            faq["question"],
            "RETRIEVAL_DOCUMENT"
        )

        faq_index.append({
            "question": faq["question"],
            "answer": faq["answer"],
            "embedding": embedding
        })

    return faq_index


def search_faq(question):
    faq_index = get_faq_index()

    query_embedding = get_embedding(
        question,
        "RETRIEVAL_QUERY"
    )

    results = []

    for faq in faq_index:
        similarity = cosine_similarity(
            query_embedding,
            faq["embedding"]
        )

        results.append({
            "question": faq["question"],
            "answer": faq["answer"],
            "similarity": similarity
        })

    results.sort(
        key=lambda item: item["similarity"],
        reverse=True
    )

    best_match = results[0]

    if best_match["similarity"] < SIMILARITY_THRESHOLD:
        return None

    return best_match