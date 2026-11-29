"""Persistence for user accounts (data owned by the Authentication module).

All SQL for the users table lives here, behind the Data Access boundary.
"""
from contextlib import closing
import sqlite3

from Data_Access.database import get_connection


class DuplicateEmailError(Exception):
    """Raised when an account with the same email already exists."""


_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    email         TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL,
    created_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
)
"""


def init_schema():
    with closing(get_connection()) as connection:
        with connection:
            connection.execute(_SCHEMA)


def create_user(email, password_hash, role):
    """Insert a user and return the new id. Raises DuplicateEmailError."""
    with closing(get_connection()) as connection:
        try:
            with connection:
                cursor = connection.execute(
                    "INSERT INTO users (email, password_hash, role) VALUES (?, ?, ?)",
                    (email, password_hash, role),
                )
        except sqlite3.IntegrityError as exc:
            if "UNIQUE" in str(exc).upper():
                raise DuplicateEmailError(email) from exc
            raise
        return cursor.lastrowid


def find_by_email(email):
    with closing(get_connection()) as connection:
        row = connection.execute(
            "SELECT id, email, password_hash, role FROM users WHERE email = ?",
            (email,),
        ).fetchone()
    return dict(row) if row else None


def find_by_id(user_id):
    with closing(get_connection()) as connection:
        row = connection.execute(
            "SELECT id, email, password_hash, role FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    return dict(row) if row else None
