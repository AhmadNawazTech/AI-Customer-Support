
def validate_order_arguments(arguments):

    allowed_fields = {"order_id", "customer_email"}

    # Check required fields and unexpected fields
    if set(arguments.keys()) != allowed_fields:
        raise ValueError("Invalid or missing fields.")

    # Order ID must be an integer
    if type(arguments["order_id"]) is not int:
        raise ValueError("Order ID must be an integer.")

    # Email can be a string or None
    email = arguments["customer_email"]

    if email is not None and not isinstance(email, str):
        raise ValueError("Customer email must be a string or None.")

    return True


# Test 1: Missing customer_email
test_1 = {
    "order_id": 5
}

# Test 2: Nullable customer_email
test_2 = {
    "order_id": 5,
    "customer_email": None
}

# Test 3: Invalid order_id
test_3 = {
    "order_id": "five",
    "customer_email": "ahmad@gmail.com"
}


tests = [test_1, test_2, test_3]

for number, arguments in enumerate(tests, start=1):

    try:
        validate_order_arguments(arguments)
        print(f"Test {number}: Valid arguments!")

    except ValueError as error:
        print(f"Test {number}: Validation failed: {error}")
