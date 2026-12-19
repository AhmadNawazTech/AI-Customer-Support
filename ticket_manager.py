"""Support-ticket data operations shared by the customer app and dashboard."""

import re
from datetime import datetime, timedelta, timezone

from database import db_connection, execute_sql, initialize_database, is_postgresql


def create_ticket_table():
    """Backward-compatible name; core initialization creates the ticket table."""
    initialize_database()


def create_ticket(name, email, issue):
    initialize_database()
    with db_connection() as connection:
        cursor = connection.cursor()
        sql = """INSERT INTO tickets (customer_name, customer_email, issue)
                 VALUES (?, ?, ?)"""
        if is_postgresql():
            execute_sql(cursor, sql + " RETURNING id", (name.strip(), email.strip().lower(), issue.strip()))
            ticket_id = cursor.fetchone()[0]
        else:
            execute_sql(cursor, sql, (name.strip(), email.strip().lower(), issue.strip()))
            ticket_id = cursor.lastrowid
        return ticket_id


def is_valid_email(email):
    pattern = r"^[\w.+-]+@[\w-]+\.[\w.-]+$"
    return re.match(pattern, email.strip()) is not None


def get_tickets():
    initialize_database()
    with db_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            """SELECT id, customer_name, customer_email, issue, status,
                      created_at, assigned_to, resolved_at
               FROM tickets ORDER BY id DESC"""
        )
        return cursor.fetchall()


def update_ticket_status(ticket_id, new_status):
    allowed_statuses = {"Open", "In Progress", "Resolved"}
    if new_status not in allowed_statuses:
        raise ValueError("Invalid ticket status")

    now = datetime.now(timezone.utc)
    if is_postgresql():
        resolved_at = now if new_status == "Resolved" else None
        expires_at = now + timedelta(days=365) if new_status == "Resolved" else None
    else:
        resolved_at = now.isoformat() if new_status == "Resolved" else None
        expires_at = (now + timedelta(days=365)).isoformat() if new_status == "Resolved" else None

    initialize_database()
    with db_connection() as connection:
        cursor = connection.cursor()
        execute_sql(
            cursor,
            """UPDATE tickets
               SET status = ?, resolved_at = ?, expires_at = ?
               WHERE id = ?""",
            (new_status, resolved_at, expires_at, ticket_id),
        )
        return cursor.rowcount > 0


def escalate_to_human(name, email, issue):
    ticket_id = create_ticket(name, email, issue)
    return (
        f"Your support ticket has been created successfully. "
        f"Your ticket ID is #{ticket_id}. "
        "Our support team will review your issue."
    )


if __name__ == "__main__":
    message = escalate_to_human(
        "Demo Customer",
        "demo.customer@example.com",
        "My demo order has not arrived.",
    )
    print(message)
