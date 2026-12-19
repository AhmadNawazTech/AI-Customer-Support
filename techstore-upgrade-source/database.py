import sqlite3

DB_NAME = "support.db"


def create_database():

    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_message TEXT NOT NULL,
            ai_response TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.commit()
    connection.close()

    # Initialize orders table as well
    create_orders_table()


def save_conversation(customer_message, ai_response):

    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()

    cursor.execute(
        """
        INSERT INTO conversations (
            customer_message,
            ai_response
        )
        VALUES (?, ?)
    """,
        (customer_message, ai_response),
    )

    connection.commit()
    connection.close()


def get_conversations():

    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()

    cursor.execute("""
        SELECT id, customer_message, ai_response, created_at
        FROM conversations
        ORDER BY id DESC
    """)

    conversations = cursor.fetchall()

    connection.close()

    return conversations


def create_orders_table():
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            order_number TEXT PRIMARY KEY,
            customer_email TEXT NOT NULL,
            status TEXT NOT NULL,
            tracking_number TEXT,
            estimated_delivery TEXT
        )
    """)

    # Demo orders for testing
    demo_orders = [
        ("5", "ahmad@gmail.com", "Shipped", "TRK1005", "2026-11-28"),
        ("6", "ali@gmail.com", "Processing", None, "2026-11-30"),
        ("7", "customer@gmail.com", "Delivered", "TRK1007", "2026-11-24"),
        ("105", "demo.customer@example.com", "Shipped","TRK-DEMO-105", "2026-12-23"),
    ]

    cursor.executemany(
        """
        INSERT OR IGNORE INTO orders
        (order_number, customer_email, status,
        tracking_number, estimated_delivery)
        VALUES (?, ?, ?, ?, ?)
    """,
        demo_orders,
    )

    connection.commit()
    connection.close()


def get_order_by_number(order_number):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT * FROM orders
        WHERE order_number = ?
    """,
        (str(order_number),),
    )

    order = cursor.fetchone()
    connection.close()

    return order


def get_order_by_email(order_number, customer_email):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()

    cursor.execute("""
        SELECT * FROM orders
        WHERE order_number = ?
        AND customer_email = ?
    """, (str(order_number), customer_email.strip().lower()))

    order = cursor.fetchone()
    connection.close()

    return order


def cancel_order(order_number, customer_email):
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()

    cursor.execute("""
        SELECT status FROM orders
        WHERE order_number = ?
        AND customer_email = ?
    """, (str(order_number), customer_email.strip().lower()))

    order = cursor.fetchone()

    if not order:
        connection.close()
        return "Order not found or email does not match."

    if order[0] != "Processing":
        connection.close()
        return f"Cannot cancel order. Current status: {order[0]}"

    cursor.execute("""
        UPDATE orders
        SET status = 'Cancelled'
        WHERE order_number = ?
        AND customer_email = ?
        AND status = 'Processing'
    """, (str(order_number), customer_email.strip().lower()))

    connection.commit()
    updated = cursor.rowcount
    connection.close()

    if updated == 1:
        return f"Order #{order_number} has been cancelled successfully."

    return "Order cancellation could not be completed."


def update_order_status(order_number, new_status):
    allowed_statuses = [
        "Processing",
        "Shipped",
        "Delivered",
        "Cancelled"
    ]

    if new_status not in allowed_statuses:
        return "Invalid order status."

    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE orders
        SET status = ?
        WHERE order_number = ?
    """, (new_status, str(order_number)))

    updated = cursor.rowcount

    connection.commit()
    connection.close()

    if updated == 1:
        return f"Order #{order_number} status updated to {new_status}."

    return "Order not found."


if __name__ == "__main__":
    create_database()

    conversations = get_conversations()

    print("Saved Customer Conversations")
    print("-----------------------------")

    create_orders_table()
    order = get_order_by_number("5")
    print("Test Order:", order)

    create_orders_table()
    order = get_order_by_email("5", "wrong@gmail.com")
    print("Verified Order:", order)

    for conversation in conversations:
        print("ID:", conversation[0])
        print("Customer:", conversation[1])
        print("AI:", conversation[2])
        print("Date:", conversation[3])
        print("-----------------------------")