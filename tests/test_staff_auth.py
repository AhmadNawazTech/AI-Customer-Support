"""Tests for staff passwords, bootstrap, and server-side ticket authorization."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import auth
import database
import ticket_manager


class StaffAuthTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "staff_test.db"
        self.old_env = {
            key: os.environ.get(key)
            for key in ("DATABASE_URL", "SQLITE_DB_PATH", "SEED_DEMO_DATA")
        }
        os.environ.pop("DATABASE_URL", None)
        os.environ["SQLITE_DB_PATH"] = str(self.db_path)
        os.environ["SEED_DEMO_DATA"] = "false"
        database._initialized_database_key = None
        database.create_database(seed_demo_data=False)

    def tearDown(self):
        for key, value in self.old_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        database._initialized_database_key = None
        self.temp_dir.cleanup()

    def create_admin(self):
        with patch.dict(os.environ, {
            "STAFF_BOOTSTRAP_EMAIL": "admin@example.com",
            "STAFF_BOOTSTRAP_NAME": "Test Administrator",
            "STAFF_BOOTSTRAP_PASSWORD": "temporary-admin-password-123",
        }):
            self.assertEqual(auth.bootstrap_admin_from_secrets(), "created")
        staff = auth.authenticate_staff("admin@example.com", "temporary-admin-password-123")
        self.assertIsNotNone(staff)
        auth.set_own_password(staff["id"], "permanent-admin-password-456")
        return auth.get_staff_profile(staff["id"])

    def test_unknown_email_and_wrong_password_are_rejected(self):
        self.assertIsNone(auth.authenticate_staff("missing@example.com", "some-password"))
        with patch.dict(os.environ, {
            "STAFF_BOOTSTRAP_EMAIL": "admin@example.com",
            "STAFF_BOOTSTRAP_NAME": "Test Administrator",
            "STAFF_BOOTSTRAP_PASSWORD": "temporary-admin-password-123",
        }):
            auth.bootstrap_admin_from_secrets()
        self.assertIsNone(auth.authenticate_staff("admin@example.com", "incorrect-password"))

    def test_scrypt_hash_is_salted_and_verifies(self):
        first = auth.hash_password("a-strong-test-password")
        second = auth.hash_password("a-strong-test-password")
        self.assertNotEqual(first, second)
        self.assertTrue(auth.verify_password("a-strong-test-password", first))
        self.assertFalse(auth.verify_password("wrong-password", first))
        self.assertFalse(auth.verify_password("a-strong-test-password", "not-a-hash"))
        self.assertNotIn("a-strong-test-password", first)

    def test_one_time_bootstrap_and_mandatory_password_change(self):
        settings = {
            "STAFF_BOOTSTRAP_EMAIL": "admin@example.com",
            "STAFF_BOOTSTRAP_NAME": "First Admin",
            "STAFF_BOOTSTRAP_PASSWORD": "temporary-admin-password-123",
        }
        with patch.dict(os.environ, settings):
            self.assertEqual(auth.bootstrap_admin_from_secrets(), "created")
            staff = auth.authenticate_staff("admin@example.com", settings["STAFF_BOOTSTRAP_PASSWORD"])
            self.assertTrue(staff["must_change_password"])
            auth.set_own_password(staff["id"], "replacement-admin-password-456")
            self.assertIsNone(auth.authenticate_staff("admin@example.com", settings["STAFF_BOOTSTRAP_PASSWORD"]))
            updated = auth.authenticate_staff("admin@example.com", "replacement-admin-password-456")
            self.assertFalse(updated["must_change_password"])

            os.environ["STAFF_BOOTSTRAP_EMAIL"] = "second@example.com"
            os.environ["STAFF_BOOTSTRAP_NAME"] = "Second Admin"
            os.environ["STAFF_BOOTSTRAP_PASSWORD"] = "second-temporary-password-123"
            self.assertEqual(auth.bootstrap_admin_from_secrets(), "already_configured")
        self.assertEqual(auth.count_staff_users(), 1)

    def test_admin_creates_agent_with_temporary_password(self):
        admin = self.create_admin()
        created = auth.create_agent_account(admin["id"], "agent@example.com", "Support Agent")
        agent = auth.authenticate_staff("agent@example.com", created["temporary_password"])
        self.assertIsNotNone(agent)
        self.assertEqual(agent["role"], "agent")
        self.assertTrue(agent["must_change_password"])
        self.assertEqual(created["email"], "agent@example.com")

    def test_agents_only_see_and_update_their_assigned_tickets(self):
        admin = self.create_admin()
        agent_one = auth.create_agent_account(admin["id"], "one@example.com", "Agent One")
        agent_two = auth.create_agent_account(admin["id"], "two@example.com", "Agent Two")
        ticket_one = ticket_manager.create_ticket("Customer One", "one-customer@example.com", "Issue one")
        ticket_two = ticket_manager.create_ticket("Customer Two", "two-customer@example.com", "Issue two")
        ticket_unassigned = ticket_manager.create_ticket("Customer Three", "three-customer@example.com", "Issue three")

        self.assertTrue(ticket_manager.assign_ticket(ticket_one, agent_one["id"], admin["id"]))
        self.assertTrue(ticket_manager.assign_ticket(ticket_two, agent_two["id"], admin["id"]))

        one_tickets = ticket_manager.get_tickets(agent_one["id"])
        two_tickets = ticket_manager.get_tickets(agent_two["id"])
        admin_tickets = ticket_manager.get_tickets(admin["id"])
        self.assertEqual([row[0] for row in one_tickets], [ticket_one])
        self.assertEqual([row[0] for row in two_tickets], [ticket_two])
        self.assertEqual({row[0] for row in admin_tickets}, {ticket_one, ticket_two, ticket_unassigned})

        self.assertTrue(ticket_manager.update_ticket_status(ticket_one, "In Progress", agent_one["id"]))
        self.assertFalse(ticket_manager.update_ticket_status(ticket_two, "Resolved", agent_one["id"]))
        self.assertFalse(ticket_manager.update_ticket_status(ticket_unassigned, "Resolved", agent_one["id"]))
        self.assertTrue(ticket_manager.update_ticket_status(ticket_two, "Resolved", admin["id"]))
        with self.assertRaises(PermissionError):
            ticket_manager.assign_ticket(ticket_unassigned, agent_one["id"], agent_one["id"])

    def test_deactivated_agent_loses_ticket_access(self):
        admin = self.create_admin()
        agent = auth.create_agent_account(admin["id"], "inactive@example.com", "Inactive Agent")
        ticket_id = ticket_manager.create_ticket("Customer", "customer@example.com", "Need help")
        ticket_manager.assign_ticket(ticket_id, agent["id"], admin["id"])
        self.assertTrue(auth.set_agent_active(admin["id"], agent["id"], False))
        self.assertIsNone(auth.authenticate_staff("inactive@example.com", agent["temporary_password"]))
        with self.assertRaises(PermissionError):
            ticket_manager.get_tickets(agent["id"])

    def test_agent_cannot_create_another_staff_account(self):
        admin = self.create_admin()
        agent = auth.create_agent_account(admin["id"], "agent@example.com", "Support Agent")
        with self.assertRaises(PermissionError):
            auth.create_agent_account(agent["id"], "second-agent@example.com", "Second Agent")


    def test_admin_can_generate_new_agent_password(self):
        admin = self.create_admin()
        agent = auth.create_agent_account(
            admin["id"], "agent@example.com", "Support Agent"
        )

        old_password = agent["temporary_password"]

        credentials = auth.generate_agent_temporary_password(
            admin["id"], agent["id"]
        )

        self.assertIsNotNone(credentials)
        new_password = credentials["temporary_password"]

        self.assertNotEqual(old_password, new_password)

        # The previous temporary password must no longer work.
        self.assertIsNone(
            auth.authenticate_staff("agent@example.com", old_password)
        )

        # The new password must work and require a mandatory password change.
        updated_agent = auth.authenticate_staff(
            "agent@example.com", new_password
        )
        self.assertIsNotNone(updated_agent)
        self.assertTrue(updated_agent["must_change_password"])

        # An agent must not be allowed to generate another agent password.
        with self.assertRaises(PermissionError):
            auth.generate_agent_temporary_password(
                agent["id"], agent["id"]
            )


if __name__ == "__main__":
    unittest.main()