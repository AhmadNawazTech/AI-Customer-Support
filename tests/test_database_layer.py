"""Automated tests for the portable SQLite/PostgreSQL data layer.

These tests use temporary SQLite files and do not require Gemini or Neon.
"""

import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

import database
import ticket_manager
from order_tools import check_order, get_tracking
from contextlib import contextmanager


@contextmanager
def sqlite_connection(path):
    """Open a SQLite connection and always close it after use."""
    connection = sqlite3.connect(path)
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


class DatabaseLayerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_support.db"
        self.old_database_url = os.environ.pop("DATABASE_URL", None)
        self.old_db_path = os.environ.get("SQLITE_DB_PATH")
        self.old_seed = os.environ.get("SEED_DEMO_DATA")
        os.environ["SQLITE_DB_PATH"] = str(self.db_path)
        os.environ["SEED_DEMO_DATA"] = "true"
        database.create_database()

    def tearDown(self):
        self.temp_dir.cleanup()
        if self.old_database_url is not None:
            os.environ["DATABASE_URL"] = self.old_database_url
        if self.old_db_path is None:
            os.environ.pop("SQLITE_DB_PATH", None)
        else:
            os.environ["SQLITE_DB_PATH"] = self.old_db_path
        if self.old_seed is None:
            os.environ.pop("SEED_DEMO_DATA", None)
        else:
            os.environ["SEED_DEMO_DATA"] = self.old_seed

    def test_database_initialization_is_idempotent(self):
        database.create_database()
        database.create_database()
        with sqlite_connection(self.db_path) as connection:
            versions = connection.execute(
                "SELECT version FROM schema_migrations"
            ).fetchall()
            self.assertEqual(versions, [(database.SCHEMA_VERSION,)])

    def test_demo_orders_are_seeded_and_verified(self):
        result = check_order("5", "AHMAD@gmail.com")
        self.assertEqual(result["order_id"], "5")
        self.assertEqual(result["status"], "Shipped")

        mismatch = check_order("5", "wrong@example.com")
        self.assertIn("error", mismatch)

    def test_tracking_handles_missing_tracking_number(self):
        result = get_tracking("6", "ali@gmail.com")
        self.assertEqual(result, {"message": "Tracking is not available yet."})

    def test_conversation_schema_supports_session_and_expiry(self):
        database.save_conversation(
            "Where is my order?",
            "Please provide your order number.",
            session_id="anonymous-test-session",
        )
        with sqlite_connection(self.db_path) as connection:
            row = connection.execute(
                """SELECT customer_message, ai_response, session_id, expires_at
                   FROM conversations ORDER BY id DESC LIMIT 1"""
            ).fetchone()
        self.assertEqual(row[0], "Where is my order?")
        self.assertEqual(row[2], "anonymous-test-session")
        self.assertIsNotNone(row[3])

    def test_retention_cleanup_removes_expired_conversations(self):
        database.save_conversation(
            "expired question",
            "expired answer",
            session_id="expired-session",
            retention_days=-1,
        )
        result = database.purge_expired_data()
        self.assertGreaterEqual(result["conversations_deleted"], 1)
        with sqlite_connection(self.db_path) as connection:
            count = connection.execute(
                "SELECT COUNT(*) FROM conversations WHERE session_id = ?",
                ("expired-session",),
            ).fetchone()[0]
        self.assertEqual(count, 0)

    def test_ticket_creation_and_resolution_expiry(self):
        ticket_id = ticket_manager.create_ticket(
            "Demo Customer",
            "demo.customer@example.com",
            "A demo support request",
        )
        from unittest.mock import patch
        import auth

        with patch.dict(
            os.environ,
            {
                "STAFF_BOOTSTRAP_EMAIL": "phase1-admin@example.com",
                "STAFF_BOOTSTRAP_NAME": "Phase 1 Test Admin",
                "STAFF_BOOTSTRAP_PASSWORD": "phase1-test-password-123",
            },
        ):
            auth.bootstrap_admin_from_secrets()
        admin = auth.authenticate_staff(
            "phase1-admin@example.com", "phase1-test-password-123"
        )
        self.assertIsNotNone(admin)
        self.assertTrue(
            ticket_manager.update_ticket_status(ticket_id, "Resolved", admin["id"])
        )
        with sqlite_connection(self.db_path) as connection:
            row = connection.execute(
                "SELECT status, resolved_at, expires_at FROM tickets WHERE id = ?",
                (ticket_id,),
            ).fetchone()
        self.assertEqual(row[0], "Resolved")
        self.assertIsNotNone(row[1])
        self.assertIsNotNone(row[2])

    def test_existing_legacy_database_is_migrated_without_losing_records(self):
        legacy_path = Path(self.temp_dir.name) / "legacy.db"
        with sqlite_connection(legacy_path) as connection:
            connection.execute(
                """CREATE TABLE conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    customer_message TEXT NOT NULL,
                    ai_response TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )"""
            )
            connection.execute(
                "INSERT INTO conversations(customer_message, ai_response) VALUES (?, ?)",
                ("legacy question", "legacy answer"),
            )
            connection.execute(
                """CREATE TABLE tickets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    customer_name TEXT NOT NULL,
                    customer_email TEXT NOT NULL,
                    issue TEXT NOT NULL,
                    status TEXT DEFAULT 'Open',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )"""
            )
            connection.commit()

        os.environ["SQLITE_DB_PATH"] = str(legacy_path)
        database.initialize_database()
        with sqlite_connection(legacy_path) as connection:
            conversation = connection.execute(
                "SELECT customer_message, ai_response, session_id, expires_at FROM conversations"
            ).fetchone()
            ticket_columns = {
                row[1]
                for row in connection.execute("PRAGMA table_info(tickets)").fetchall()
            }
        self.assertEqual(conversation[:2], ("legacy question", "legacy answer"))
        with sqlite_connection(legacy_path) as connection:
            conversation_columns = {
                row[1]
                for row in connection.execute(
                    "PRAGMA table_info(conversations)"
                ).fetchall()
        }

        self.assertIn("session_id", conversation_columns)
        self.assertIn("assigned_to", ticket_columns)
        self.assertIn("resolved_at", ticket_columns)
        self.assertIn("expires_at", ticket_columns)


if __name__ == "__main__":
    unittest.main()
