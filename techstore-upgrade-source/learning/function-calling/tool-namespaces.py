# Organize functions into namespaces

tools = {

    "orders": {
        "check_status": "Check order delivery status",
        "cancel_order": "Cancel an existing order"
    },

    "payments": {
        "verify_payment": "Verify customer payment",
        "check_refund": "Check refund status"
    },

    "support": {
        "create_ticket": "Create a support ticket",
        "contact_support": "Contact human support"
    }

}


# Display available namespaces
for namespace, functions in tools.items():

    print(f"\nNamespace: {namespace}")

    for function_name, description in functions.items():

        full_name = f"{namespace}.{function_name}"

        print(f"  {full_name}: {description}")