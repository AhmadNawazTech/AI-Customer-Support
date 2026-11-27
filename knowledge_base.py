import json
from difflib import SequenceMatcher

def load_faqs():
    """Load FAQs from the JSON file."""

    with open("data/faqs.json", "r", encoding="utf-8") as file:
        return json.load(file)




def search_faq(user_question):
    faqs = load_faqs()

    keywords = {
        "delivery": [
            "delivery", "parcel", "shipping", "arrive",
            "arrival", "shipment", "dispatch", "receive"
        ],
        "return": [
            "return", "back", "refund", "exchange"
        ],
        "payment": [
            "payment", "pay", "paid", "cash",
            "bank", "transfer", "method"
        ],
        "contact": [
            "contact", "support", "email", "help"
        ]
    }

    question = user_question.lower()

    scores = {}

    for category, words in keywords.items():
        scores[category] = sum(
            1 for word in words
            if word in question
        )

    best_category = max(scores, key=lambda category: scores[category])

    if scores[best_category] == 0:
        return None

    faq_mapping = {
        "delivery": "How long does delivery take?",
        "return": "What is your return policy?",
        "payment": "Which payment methods do you accept?",
        "contact": "How can I contact customer support?"
    }

    target_question = faq_mapping[best_category]

    for faq in faqs:
        if faq["question"] == target_question:
            return faq["answer"]

    return None




if __name__ == "__main__":

    question = input("Ask a FAQ question: ")

    answer = search_faq(question)

    if answer:
        print("FAQ Answer:", answer)
    else:
        print("No matching FAQ found.")