"""Staff authentication, one-time admin bootstrap, and role management.

Passwords are hashed with the standard-library scrypt KDF. Staff identity and
role are always reloaded from the database before privileged operations.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import re
import secrets
from typing import Any

from database import db_connection, execute_sql, initialize_database, is_postgresql

SCRYPT_N = 2**14
SCRYPT_R = 8
SCRYPT_P = 1
SCRYPT_DKLEN = 64
MIN_PASSWORD_LENGTH = 12
VALID_ROLES = {"admin", "agent"}


def _config_value(name: str):
    value = os.getenv(name)
    if value not in (None, ""):
        return value
    try:
        import streamlit as st

        return st.secrets.get(name)
    except Exception:
        return None


def is_valid_staff_email(email: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", (email or "").strip()))


def validate_new_password(password: str) -> None:
    if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"Password must contain at least {MIN_PASSWORD_LENGTH} characters.")
    if len(password) > 256:
        raise ValueError("Password must not exceed 256 characters.")


def hash_password(password: str) -> str:
    """Return a salted scrypt password hash suitable for database storage."""
    validate_new_password(password)
    salt = secrets.token_bytes(16)
    derived = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        dklen=SCRYPT_DKLEN,
    )
    encode = lambda value: base64.b64encode(value).decode("ascii")
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${encode(salt)}${encode(derived)}"


def verify_password(password: str, encoded_hash: str) -> bool:
    if not isinstance(password, str) or len(password) > 256 or not isinstance(encoded_hash, str):
        return False
    try:
        algorithm, n_text, r_text, p_text, salt_text, digest_text = encoded_hash.split("$")
        if algorithm != "scrypt":
            return False
        n, r, p = int(n_text), int(r_text), int(p_text)
        # Bound parameters read from the database to prevent a corrupted hash
        # from requesting unbounded CPU or memory during authentication.
        if n not in {2**14, 2**15, 2**16} or r not in {8} or p not in {1, 2}:
            return False
        salt = base64.b64decode(salt_text, validate=True)
        expected = base64.b64decode(digest_text, validate=True)
        actual = hashlib.scrypt(
            password.encode("utf-8"), salt=salt, n=n, r=r, p=p,
            dklen=len(expected),
        )
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError, UnicodeError):
        return False


def _staff_profile(row) -> dict[str, Any] | None:
    if row is None:
        return None
    return {
        "id": row[0],
        "email": row[1],
        "full_name": row[2],
        "role": row[3],
        "is_active": bool(row[4]),
        "must_change_password": bool(row[5]),
    }


def get_staff_by_email(email: str):
    initialize_database()
    with db_connection() as connection:
        cursor = connection.cursor()
        execute_sql(
            cursor,
            """SELECT id, email, full_name, password_hash, role, is_active,
                        must_change_password
                FROM staff_users WHERE LOWER(email) = ?""",
            ((email or "").strip().lower(),),
        )
        return cursor.fetchone()


def get_staff_profile(staff_id: int):
    initialize_database()
    with db_connection() as connection:
        cursor = connection.cursor()
        execute_sql(
            cursor,
            """SELECT id, email, full_name, role, is_active, must_change_password
                FROM staff_users WHERE id = ?""",
            (staff_id,),
        )
        return _staff_profile(cursor.fetchone())


def count_staff_users() -> int:
    initialize_database()
    with db_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT COUNT(*) FROM staff_users")
        return int(cursor.fetchone()[0])


def bootstrap_admin_from_secrets() -> str:
    """Create the first admin once, when bootstrap settings are configured.

    Returns ``created``, ``already_configured`` or ``missing_configuration``.
    The bootstrap credentials are ignored as soon as any staff account exists.
    """
    initialize_database()
    if count_staff_users() > 0:
        return "already_configured"

    email = str(_config_value("STAFF_BOOTSTRAP_EMAIL") or "").strip().lower()
    full_name = str(_config_value("STAFF_BOOTSTRAP_NAME") or "").strip()
    password = _config_value("STAFF_BOOTSTRAP_PASSWORD")
    if not email or not full_name or not password:
        return "missing_configuration"
    if not is_valid_staff_email(email):
        raise ValueError("STAFF_BOOTSTRAP_EMAIL must be a valid email address.")
    validate_new_password(str(password))

    encoded_hash = hash_password(str(password))
    with db_connection() as connection:
        cursor = connection.cursor()
        # The email uniqueness constraint prevents duplicate bootstrap accounts
        # if two app workers initialize at the same time.
        if is_postgresql():
            execute_sql(
                cursor,
                """INSERT INTO staff_users
                    (email, full_name, password_hash, role, is_active, must_change_password)
                    VALUES (?, ?, ?, 'admin', TRUE, TRUE)
                    ON CONFLICT(email) DO NOTHING""",
                (email, full_name, encoded_hash),
            )
        else:
            execute_sql(
                cursor,
                """INSERT OR IGNORE INTO staff_users
                    (email, full_name, password_hash, role, is_active, must_change_password)
                    VALUES (?, ?, ?, 'admin', 1, 1)""",
                (email, full_name, encoded_hash),
            )
        created = cursor.rowcount == 1
    return "created" if created else "already_configured"


def authenticate_staff(email: str, password: str):
    """Authenticate active staff and return a safe profile or ``None``."""
    row = get_staff_by_email(email)
    if row is None:
        # Perform a fixed-cost KDF for unknown addresses to reduce account
        # enumeration through response-time differences.
        _dummy_hash = "scrypt$16384$8$1$MDEyMzQ1Njc4OWFiY2RlZg==$AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=="
        verify_password(password or "", _dummy_hash)
        return None

    password_hash = row[3]
    is_active = bool(row[5])
    if not is_active or not verify_password(password or "", password_hash):
        return None
    return {
        "id": row[0],
        "email": row[1],
        "full_name": row[2],
        "role": row[4],
        "is_active": is_active,
        "must_change_password": bool(row[6]),
    }


def set_own_password(staff_id: int, new_password: str) -> None:
    """Set the authenticated staff member's new password and clear first-login flag."""
    validate_new_password(new_password)
    new_hash = hash_password(new_password)
    initialize_database()
    with db_connection() as connection:
        cursor = connection.cursor()
        execute_sql(
            cursor,
            """UPDATE staff_users
                SET password_hash = ?, must_change_password = FALSE,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ? AND is_active = TRUE""",
            (new_hash, staff_id),
        )
        if cursor.rowcount != 1:
            raise PermissionError("This staff account is not active or no longer exists.")


def _require_admin(admin_id: int):
    profile = get_staff_profile(admin_id)
    if not profile or not profile["is_active"] or profile["role"] != "admin":
        raise PermissionError("Administrator access is required for this action.")
    return profile


def create_agent_account(admin_id: int, email: str, full_name: str):
    """Create an active support-agent account and return its one-time password."""
    _require_admin(admin_id)
    email = (email or "").strip().lower()
    full_name = (full_name or "").strip()
    if not is_valid_staff_email(email):
        raise ValueError("Enter a valid staff email address.")
    if not full_name or len(full_name) > 120:
        raise ValueError("Enter a staff name between 1 and 120 characters.")
    if get_staff_by_email(email):
        raise ValueError("A staff account with this email already exists.")

    temporary_password = secrets.token_urlsafe(18)
    password_hash = hash_password(temporary_password)
    initialize_database()
    with db_connection() as connection:
        cursor = connection.cursor()
        if is_postgresql():
            execute_sql(
                cursor,
                """INSERT INTO staff_users
                    (email, full_name, password_hash, role, is_active, must_change_password)
                    VALUES (?, ?, ?, 'agent', TRUE, TRUE) RETURNING id""",
                (email, full_name, password_hash),
            )
            staff_id = cursor.fetchone()[0]
        else:
            execute_sql(
                cursor,
                """INSERT INTO staff_users
                    (email, full_name, password_hash, role, is_active, must_change_password)
                    VALUES (?, ?, ?, 'agent', 1, 1)""",
                (email, full_name, password_hash),
            )
            staff_id = cursor.lastrowid
    return {"id": staff_id, "email": email, "full_name": full_name, "temporary_password": temporary_password}


def list_staff_agents(admin_id: int):
    _require_admin(admin_id)
    initialize_database()
    with db_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            """SELECT id, email, full_name, is_active, created_at
                FROM staff_users WHERE role = 'agent' ORDER BY full_name, email"""
        )
        return cursor.fetchall()


def set_agent_active(admin_id: int, agent_id: int, is_active: bool) -> bool:
    _require_admin(admin_id)
    initialize_database()
    with db_connection() as connection:
        cursor = connection.cursor()
        execute_sql(
            cursor,
            """UPDATE staff_users SET is_active = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ? AND role = 'agent'""",
            (bool(is_active), agent_id),
        )
        return cursor.rowcount == 1


def reset_agent_password(admin_id: int, agent_id: int, new_password: str) -> bool:
    """Allow an active admin to reset an agent's password."""
    _require_admin(admin_id)
    validate_new_password(new_password)

    password_hash = hash_password(new_password)
    initialize_database()

    with db_connection() as connection:
        cursor = connection.cursor()
        execute_sql(
            cursor,
            """UPDATE staff_users
               SET password_hash = ?,
                   must_change_password = TRUE,
                   updated_at = CURRENT_TIMESTAMP
               WHERE id = ? AND role = 'agent'""",
            (password_hash, agent_id),
        )
        return cursor.rowcount == 1

def generate_agent_temporary_password(admin_id: int, agent_id: int):
    """Generate a new one-time password for an agent."""
    _require_admin(admin_id)

    temporary_password = secrets.token_urlsafe(18)

    if not reset_agent_password(admin_id, agent_id, temporary_password):
        return None

    return {
        "agent_id": agent_id,
        "temporary_password": temporary_password,
    }
