# TechStore tool registry

tool_registry = {
    "orders.check_status": "Check the status of a customer order.",
    "orders.cancel_order": "Cancel an existing customer order.",
    "payments.verify_payment": "Verify a customer's payment.",
    "payments.check_refund": "Check the status of a refund.",
    "support.create_ticket": "Create a customer support ticket.",
    "support.contact_support": "Connect a customer with human support."
}



def search_tools(query):

    query_words = set(query.lower().split())

    results = []

    for name, description in tool_registry.items():

        searchable_text = f"{name} {description}".lower()

        score = sum(
            1 for word in query_words
            if word != "my" and word in searchable_text
        )

        if score >= 3:
            results.append({
                "name": name,
                "description": description,
                "score": score
            })

    results.sort(key=lambda item: item["score"], reverse=True)

    return results


# Search for a tool
customer_request = "check my order status"

matches = search_tools(customer_request)

print("Customer request:", customer_request)
print("\nMatching tools:")
print("----------------")

for tool in matches:
    print("Tool:", tool["name"])
    print("Description:", tool["description"])