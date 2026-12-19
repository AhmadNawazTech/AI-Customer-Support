from database import (
    get_order_by_number,
    get_order_by_email,
)


def check_order(order_id, customer_email):
    """Check an order after verifying the customer's email."""

    order = get_order_by_email(
        order_id,
        customer_email
    )

    if not order:
        return {"error": "Order not found or email does not match."}

    return {
        "order_id": order[0],
        "status": order[2]
    }


def get_tracking(order_id, customer_email):
    """Get tracking information after email verification."""

    order = get_order_by_email(
        order_id,
        customer_email
    )

    if not order:
        return {"error": "Order not found or email does not match."}

    tracking_number = order[3]

    if not tracking_number:
        return {"message": "Tracking is not available yet."}

    return {
        "order_id": order[0],
        "tracking_number": tracking_number,
        "status": order[2],
        "estimated_delivery": order[4]
    }


def get_shipping_policy():
    """Return the store's shipping policy."""

    return {
        "delivery_time": "3-5 business days",
        "shipping_fee": "Free for orders above Rs. 5,000",
        "standard_fee": "Rs. 200"
    }