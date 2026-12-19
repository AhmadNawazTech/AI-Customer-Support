"""Portable database access for local SQLite and hosted PostgreSQL.

Set DATABASE_URL to a PostgreSQL connection string to use PostgreSQL.
When DATABASE_URL is absent, the application uses SQLite at SQLITE_DB_PATH
(or support.db by default).
"""

from __future__ import annotations

import os
import sqlite3

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterator

DB_NAME = os.getenv("SQLITE_DB_PATH", "support.db")
SCHEMA_VERSION = 1
_initialized_database_key = None

DEMO_ORDERS = [
    ("5", "ahmad@gmail.com", "Shipped", "TRK1005", "2026-11-28"),
    ("6", "ali@gmail.com", "Processing", None, "2026-11-30"),
    ("7", "customer@gmail.com", "Delivered", "TRK1007", "2026-11-24"),
    ("105", "demo.customer@example.com", "Shipped", "TRK-DEMO-105", "2026-12-23"),
]


def _secret_value(name: str):
    """Read a Streamlit secret when available, without requiring Streamlit locally."""
    try:
        import streamlit as st

        return st.secrets.get(name)
    except Exception:
        return None


def _setting(name: str, default=None):
    value = os.getenv(name)
    if value not in (None, ""):
        return value
    secret = _secret_value(name)
    return default if secret in (None, "") else secret


def get_database_url():
    return _setting("DATABASE_URL")


def get_database_backend() -> str:
    url = get_database_url()
    if not url:
        return "sqlite"
    if url.startswith(("postgres://", "postgresql://")):
        return "postgresql"
    raise ValueError("DATABASE_URL must be a PostgreSQL connection URL.")


def is_postgresql() -> bool:
    return get_database_backend() == "postgresql"


def get_connection():
    """Return a DB-API connection for the configured database backend."""
    if is_postgresql():
        try:
            import psycopg
        except ImportError as exc:
            raise RuntimeError(
                "PostgreSQL is configured but psycopg is not installed. "
                "Run: pip install 'psycopg[binary]>=3.2,<4'"
            ) from exc

        database_url = get_database_url()
        if database_url.startswith("postgres://"):
            database_url = "postgresql://" + database_url[len("postgres://"):]
        return psycopg.connect(database_url, connect_timeout=10)

    db_path = Path(_setting("SQLITE_DB_PATH", "support.db")).expanduser()
    if str(db_path) != ":memory:":
        db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(
        str(db_path),
        timeout=30,
        check_same_thread=False,
    )
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 30000")
    return connection


@contextmanager
def db_connection() -> Iterator:
    """Yield a connection and consistently commit, roll back, and close it."""
    connection = get_connection()
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def execute_sql(cursor, sql: str, params=()):
    """Execute SQL using portable placeholders for SQLite and psycopg."""
    if is_postgresql():
        sql = sql.replace("?", "%s")
    cursor.execute(sql, params)
    return cursor


def _column_exists(cursor, table_name: str, column_name: str) -> bool:
    if is_postgresql():
        execute_sql(
            cursor,
            """SELECT 1
               FROM information_schema.columns
               WHERE table_schema = current_schema()
                 AND table_name = ? AND column_name = ?""",
            (table_name, column_name),
        )
        return cursor.fetchone() is not None

    cursor.execute(f'PRAGMA table_info("{table_name}")')
    return any(row[1] == column_name for row in cursor.fetchall())


def _ensure_column(cursor, table_name: str, column_name: str, column_type: str):
    if _column_exists(cursor, table_name, column_name):
        return
    if is_postgresql():
        cursor.execute(
            f'ALTER TABLE "{table_name}" ADD COLUMN IF NOT EXISTS "{column_name}" {column_type}'
        )
    else:
        cursor.execute(
            f'ALTER TABLE "{table_name}" ADD COLUMN "{column_name}" {column_type}'
        )


def _database_config_key():
    url = get_database_url()
    if url:
        return ("postgresql", url)
    return ("sqlite", str(_setting("SQLITE_DB_PATH", "support.db")))


def initialize_database(force: bool = False):
    """Create or migrate the application's core tables idempotently.

    Existing SQLite databases are upgraded in place. The same schema is
    created in PostgreSQL when DATABASE_URL is configured. This function
    creates tables but does not copy data between database servers.
    """
    global _initialized_database_key
    config_key = _database_config_key()
    if not force and _initialized_database_key == config_key:
        return

    postgres = is_postgresql()
    id_type = "BIGSERIAL PRIMARY KEY" if postgres else "INTEGER PRIMARY KEY AUTOINCREMENT"
    user_id_type = "BIGINT" if postgres else "INTEGER"

    with db_connection() as connection:
        cursor = connection.cursor()

        cursor.execute(
            """CREATE TABLE IF NOT EXISTS schema_migrations (
                   version INTEGER PRIMARY KEY,
                   applied_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
               )"""
        )

        cursor.execute(
            f"""CREATE TABLE IF NOT EXISTS staff_users (
                    id {id_type},
                    email TEXT NOT NULL UNIQUE,
                    full_name TEXT NOT NULL,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL CHECK (role IN ('admin', 'agent')),
                    is_active BOOLEAN NOT NULL DEFAULT TRUE,
                    must_change_password BOOLEAN NOT NULL DEFAULT TRUE,
                    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                )"""
        )

        cursor.execute(
            f"""CREATE TABLE IF NOT EXISTS conversations (
                    id {id_type},
                    customer_message TEXT NOT NULL,
                    ai_response TEXT NOT NULL,
                    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                )"""
        )
        _ensure_column(cursor, "conversations", "session_id", "TEXT")
        _ensure_column(cursor, "conversations", "expires_at", "TIMESTAMP")

        cursor.execute(
            """CREATE TABLE IF NOT EXISTS orders (
                   order_number TEXT PRIMARY KEY,
                   customer_email TEXT NOT NULL,
                   status TEXT NOT NULL,
                   tracking_number TEXT,
                   estimated_delivery TEXT
               )"""
        )

        cursor.execute(
            f"""CREATE TABLE IF NOT EXISTS tickets (
                    id {id_type},
                    customer_name TEXT NOT NULL,
                    customer_email TEXT NOT NULL,
                    issue TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Open',
                    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                )"""
        )
        _ensure_column(cursor, "tickets", "assigned_to", user_id_type)
        _ensure_column(cursor, "tickets", "resolved_at", "TIMESTAMP")
        _ensure_column(cursor, "tickets", "expires_at", "TIMESTAMP")

        cursor.execute(
            f"""CREATE TABLE IF NOT EXISTS products (
                    id {id_type},
                    sku TEXT NOT NULL UNIQUE,
                    name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    description TEXT NOT NULL,
                    specifications_json TEXT NOT NULL DEFAULT '{{}}',
                    price_pkr NUMERIC(12, 2) NOT NULL CHECK (price_pkr >= 0),
                    stock_quantity INTEGER NOT NULL DEFAULT 0 CHECK (stock_quantity >= 0),
                    is_active BOOLEAN NOT NULL DEFAULT TRUE,
                    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                )"""
        )

        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_conversations_created_at ON conversations(created_at)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_conversations_session_id ON conversations(session_id)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_tickets_status_created ON tickets(status, created_at)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_tickets_assigned_to ON tickets(assigned_to)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_products_active_category ON products(is_active, category)"
        )

        execute_sql(
            cursor,
            "INSERT INTO schema_migrations(version) VALUES (?) ON CONFLICT(version) DO NOTHING",
            (SCHEMA_VERSION,),
        )

    _initialized_database_key = config_key


def seed_demo_data():
    """Insert clearly synthetic demo orders without overwriting existing rows."""
    initialize_database()
    with db_connection() as connection:
        cursor = connection.cursor()
        for order in DEMO_ORDERS:
            execute_sql(
                cursor,
                """INSERT INTO orders
                   (order_number, customer_email, status, tracking_number, estimated_delivery)
                   VALUES (?, ?, ?, ?, ?)
                   ON CONFLICT(order_number) DO NOTHING""",
                order,
            )


def create_database(seed_demo_data: bool | None = None):
    """Backward-compatible startup function used by the existing app.

    Demo order seeding defaults on for local SQLite and off for PostgreSQL.
    Set SEED_DEMO_DATA=true/false to override that behavior explicitly.
    """
    initialize_database()
    configured_seed = _setting("SEED_DEMO_DATA")
    if seed_demo_data is None:
        if configured_seed is not None:
            seed_demo_data = str(configured_seed).strip().lower() in {"1", "true", "yes", "on"}
        else:
            seed_demo_data = not is_postgresql()
    if seed_demo_data:
        seed_demo_data_records()


def seed_demo_data_records():
    """Internal seed helper that avoids recursively calling create_database."""
    with db_connection() as connection:
        cursor = connection.cursor()
        for order in DEMO_ORDERS:
            execute_sql(
                cursor,
                """INSERT INTO orders
                   (order_number, customer_email, status, tracking_number, estimated_delivery)
                   VALUES (?, ?, ?, ?, ?)
                   ON CONFLICT(order_number) DO NOTHING""",
                order,
            )


def create_orders_table():
    """Compatibility wrapper retained for older imports and scripts."""
    initialize_database()


def save_conversation(customer_message, ai_response, session_id=None, retention_days=90):
    initialize_database()
    expires_at = datetime.now(timezone.utc) + timedelta(days=retention_days)
    if not is_postgresql():
        expires_at = expires_at.isoformat()
    with db_connection() as connection:
        cursor = connection.cursor()
        execute_sql(
            cursor,
            """INSERT INTO conversations
               (customer_message, ai_response, session_id, expires_at)
               VALUES (?, ?, ?, ?)""",
            (str(customer_message), str(ai_response), session_id, expires_at),
        )


def get_conversations(limit=500):
    initialize_database()
    with db_connection() as connection:
        cursor = connection.cursor()
        execute_sql(
            cursor,
            """SELECT id, customer_message, ai_response, created_at
               FROM conversations ORDER BY id DESC LIMIT ?""",
            (max(1, min(int(limit), 5000)),),
        )
        return cursor.fetchall()


def get_order_by_number(order_number):
    initialize_database()
    with db_connection() as connection:
        cursor = connection.cursor()
        execute_sql(cursor, "SELECT * FROM orders WHERE order_number = ?", (str(order_number),))
        return cursor.fetchone()


def get_order_by_email(order_number, customer_email):
    initialize_database()
    with db_connection() as connection:
        cursor = connection.cursor()
        execute_sql(
            cursor,
            """SELECT * FROM orders
               WHERE order_number = ? AND LOWER(customer_email) = ?""",
            (str(order_number), customer_email.strip().lower()),
        )
        return cursor.fetchone()


def cancel_order(order_number, customer_email):
    order = get_order_by_email(order_number, customer_email)
    if not order:
        return "Order not found or email does not match."
    if order[2] != "Processing":
        return f"Cannot cancel order. Current status: {order[2]}"
    with db_connection() as connection:
        cursor = connection.cursor()
        execute_sql(
            cursor,
            """UPDATE orders SET status = 'Cancelled'
               WHERE order_number = ? AND LOWER(customer_email) = ? AND status = 'Processing'""",
            (str(order_number), customer_email.strip().lower()),
        )
        return (
            f"Order #{order_number} has been cancelled successfully."
            if cursor.rowcount == 1
            else "Order cancellation could not be completed."
        )


def update_order_status(order_number, new_status):
    allowed_statuses = {"Processing", "Shipped", "Delivered", "Cancelled"}
    if new_status not in allowed_statuses:
        return "Invalid order status."
    with db_connection() as connection:
        cursor = connection.cursor()
        execute_sql(
            cursor,
            "UPDATE orders SET status = ? WHERE order_number = ?",
            (new_status, str(order_number)),
        )
        return (
            f"Order #{order_number} status updated to {new_status}."
            if cursor.rowcount == 1
            else "Order not found."
        )


def purge_expired_data():
    """Delete conversation records and resolved tickets past their expiry date."""
    initialize_database()
    with db_connection() as connection:
        cursor = connection.cursor()
        expiry_predicate = (
            "expires_at <= CURRENT_TIMESTAMP"
            if is_postgresql()
            else "datetime(expires_at) <= CURRENT_TIMESTAMP"
        )
        execute_sql(
            cursor,
            f"DELETE FROM conversations WHERE expires_at IS NOT NULL AND {expiry_predicate}",
        )
        conversations_deleted = cursor.rowcount
        execute_sql(
            cursor,
            f"DELETE FROM tickets WHERE expires_at IS NOT NULL AND {expiry_predicate}",
        )
        tickets_deleted = cursor.rowcount
    return {
        "conversations_deleted": conversations_deleted,
        "tickets_deleted": tickets_deleted,
    }


if __name__ == "__main__":
    create_database()
    print(f"Database backend: {get_database_backend()}")
    print("Saved customer conversations:", len(get_conversations()))
    print("Demo order #5:", get_order_by_number("5"))
