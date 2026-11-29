
from faq_service import search_faq

questions = [
    "Where is my parcel?",
    "What is the capital of France?"
]

for question in questions:
    print("\nCustomer:", question)

    result = search_faq(question)

    if result:
        print("Matched FAQ:", result["question"])
        print("Similarity:", round(result["similarity"], 4))
        print("Answer:", result["answer"])
    else:
        print("No confident FAQ match found.")
