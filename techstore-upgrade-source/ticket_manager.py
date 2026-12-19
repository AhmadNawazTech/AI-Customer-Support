import sqlite3
import re

DB_NAME = "support.db"


def create_ticket_table():

    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            customer_email TEXT NOT NULL,
            issue TEXT NOT NULL,
            status TEXT DEFAULT 'Open',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.commit()
    connection.close()


def create_ticket(name, email, issue):

    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO tickets (
            customer_name,
            customer_email,
            issue
        )
        VALUES (?, ?, ?)
    """, (name, email, issue))

    ticket_id = cursor.lastrowid

    connection.commit()
    connection.close()

    return ticket_id


def is_valid_email(email):

    pattern = r"^[\w.+-]+@[\w-]+\.[\w.-]+$"

    return re.match(pattern, email) is not None


def get_tickets():

    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()

    cursor.execute("""
        SELECT * FROM tickets
        ORDER BY id DESC
    """)

    tickets = cursor.fetchall()

    connection.close()

    return tickets


def update_ticket_status(ticket_id, new_status):

    allowed_statuses = ["Open", "In Progress", "Resolved"]

    if new_status not in allowed_statuses:
        raise ValueError("Invalid ticket status")

    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE tickets
        SET status = ?
        WHERE id = ?
    """, (new_status, ticket_id))

    connection.commit()

    updated = cursor.rowcount

    connection.close()

    return updated > 0


def escalate_to_human(name, email, issue):

    create_ticket_table()

    ticket_id = create_ticket(
        name,
        email,
        issue
    )

    return (
        f"Your support ticket has been created successfully. "
        f"Your ticket ID is #{ticket_id}. "
        f"Our support team will review your issue."
    )



if __name__ == "__main__":

    message = escalate_to_human(
        "Ahmad",
        "ahmad@example.com",
        "My order has not arrived."
    )

    print(message)