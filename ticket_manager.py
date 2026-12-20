"""Support-ticket operations with server-side staff authorization."""

import re
from datetime import datetime, timedelta, timezone

from auth import get_staff_profile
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
            return cursor.fetchone()[0]
        execute_sql(cursor, sql, (name.strip(), email.strip().lower(), issue.strip()))
        return cursor.lastrowid


def is_valid_email(email):
    pattern = r"^[\w.+-]+@[\w-]+\.[\w.-]+$"
    return re.match(pattern, email.strip()) is not None


def _authorized_staff(staff_id: int):
    profile = get_staff_profile(staff_id)
    if not profile or not profile["is_active"]:
        raise PermissionError("An active staff login is required.")
    if profile["role"] not in {"admin", "agent"}:
        raise PermissionError("This account does not have support access.")
    return profile


def get_tickets(staff_id: int):
    """Admins see every ticket; agents see only tickets assigned to them."""
    staff = _authorized_staff(staff_id)
    initialize_database()
    with db_connection() as connection:
        cursor = connection.cursor()
        if staff["role"] == "admin":
            cursor.execute(
                """SELECT t.id, t.customer_name, t.customer_email, t.issue,
                          t.status, t.created_at, t.assigned_to, t.resolved_at,
                          s.full_name AS assigned_agent
                   FROM tickets t
                   LEFT JOIN staff_users s ON s.id = t.assigned_to
                   ORDER BY t.id DESC"""
            )
        else:
            execute_sql(
                cursor,
                """SELECT t.id, t.customer_name, t.customer_email, t.issue,
                          t.status, t.created_at, t.assigned_to, t.resolved_at,
                          s.full_name AS assigned_agent
                   FROM tickets t
                   LEFT JOIN staff_users s ON s.id = t.assigned_to
                   WHERE t.assigned_to = ?
                   ORDER BY t.id DESC""",
                (staff_id,),
            )
        return cursor.fetchall()


def update_ticket_status(ticket_id, new_status, staff_id: int):
    """Update a ticket only when the authenticated staff member may access it."""
    allowed_statuses = {"Open", "In Progress", "Resolved"}
    if new_status not in allowed_statuses:
        raise ValueError("Invalid ticket status")

    staff = _authorized_staff(staff_id)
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
        if staff["role"] == "admin":
            execute_sql(
                cursor,
                """UPDATE tickets SET status = ?, resolved_at = ?, expires_at = ?
                   WHERE id = ?""",
                (new_status, resolved_at, expires_at, ticket_id),
            )
        else:
            execute_sql(
                cursor,
                """UPDATE tickets SET status = ?, resolved_at = ?, expires_at = ?
                   WHERE id = ? AND assigned_to = ?""",
                (new_status, resolved_at, expires_at, ticket_id, staff_id),
            )
        return cursor.rowcount > 0


def assign_ticket(ticket_id: int, agent_id: int | None, admin_id: int) -> bool:
    """Assign or unassign a ticket. Only an active administrator may do this."""
    admin = _authorized_staff(admin_id)
    if admin["role"] != "admin":
        raise PermissionError("Only administrators can assign tickets.")
    if agent_id is not None:
        agent = get_staff_profile(agent_id)
        if not agent or agent["role"] != "agent" or not agent["is_active"]:
            raise ValueError("Choose an active support agent.")

    initialize_database()
    with db_connection() as connection:
        cursor = connection.cursor()
        execute_sql(cursor, "UPDATE tickets SET assigned_to = ? WHERE id = ?", (agent_id, ticket_id))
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
