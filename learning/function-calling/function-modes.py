# Sample order database
orders = {
    5: {
        "status": "Processing",
        "email": "ahmad@gmail.com"
    },
    6: {
        "status": "Shipped",
        "email": "ali@gmail.com"
    }
}


# Function 1: Check order
def check_order(order_id):

    if not isinstance(order_id, int) or isinstance(order_id, bool):
        return {"error": "Invalid order ID"}

    if order_id <= 0:
        return {"error": "Order ID must be positive"}

    if order_id not in orders:
        return {"error": "Order not found"}

    return {
        "order_id": order_id,
        "status": orders[order_id]["status"]
    }


# Function 2: Cancel order
def cancel_order(order_id, email, confirmed):

    if not isinstance(order_id, int) or isinstance(order_id, bool):
        return {"error": "Invalid order ID"}

    if not isinstance(email, str) or not email.strip():
        return {"error": "Invalid email"}

    if order_id not in orders:
        return {"error": "Order not found"}

    order = orders[order_id]

    if email.strip().lower() != order["email"].lower():
        return {"error": "You are not authorized to cancel this order"}

    if order["status"] != "Processing":
        return {"error": "Only processing orders can be cancelled"}

    if confirmed is not True:
        return {"message": "Customer confirmation required"}

    order["status"] = "Cancelled"

    return {
        "success": True,
        "order_id": order_id,
        "status": "Cancelled"
    }


# Function 3: Handle cancellation safely
def handle_cancellation(order_id, customer_email):

    # Verify order
    order_result = check_order(order_id)

    if "error" in order_result:
        return order_result

    # Verify customer email
    if not isinstance(customer_email, str):
        return {"error": "Invalid email"}

    if customer_email.strip().lower() != orders[order_id]["email"].lower():
        return {"error": "You are not authorized to cancel this order"}

    # Check cancellation eligibility
    if orders[order_id]["status"] != "Processing":
        return {"error": "This order cannot be cancelled"}

    print(f"\nOrder #{order_id} is eligible for cancellation.")

    # Ask for confirmation
    confirmation = input(
        "Are you sure you want to cancel this order? (yes/no): "
    )

    if confirmation.strip().lower() != "yes":
        return {"message": "Cancellation aborted"}

    # Execute cancellation
    return cancel_order(order_id, customer_email, True)


# Main program
print("TechStore Order Cancellation")
print("----------------------------")

try:
    order_id = int(input("Enter your order ID: "))
except ValueError:
    print("Error: Please enter a valid numeric order ID.")
    raise SystemExit

customer_email = input("Enter your registered email: ")

result = handle_cancellation(order_id, customer_email)

print("\nCancellation result:", result)

print("\nUpdated order information:")
print(check_order(order_id))