"""
Backend Database Layer: SQLite User Storage (Built-in sqlite3)
==============================================================
Creates and manages `genai_chatbot/data/users.db` automatically using Python's
standard-library `sqlite3` module (no external database server required).
"""

from contextlib import contextmanager
from datetime import datetime, timezone
import sqlite3

from backend import config


@contextmanager
def get_connection():
    """Open a SQLite connection to SQLITE_DB_PATH and always close it when done."""
    db_path = config.SQLITE_DB_PATH
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row  # Lets us read columns by name: row["username"]
    try:
        yield conn
    finally:
        conn.close()


def init_db() -> None:
    """Create the `users` table if it does not already exist."""
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                username      TEXT UNIQUE NOT NULL,
                email         TEXT UNIQUE NOT NULL,
                full_name     TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                role          TEXT NOT NULL DEFAULT 'user',
                is_active     INTEGER NOT NULL DEFAULT 1,
                created_at    TEXT NOT NULL
            )
            """
        )
        conn.commit()


def create_user(
    username: str,
    email: str,
    full_name: str,
    password_hash: str,
    role: str = "user",
) -> dict:
    """Insert a new user row and return the created user as a plain dict."""
    created_at = datetime.now(timezone.utc).isoformat()
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO users (username, email, full_name, password_hash, role, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, 1, ?)
            """,
            (username.lower().strip(), email.lower().strip(), full_name.strip(), password_hash, role, created_at),
        )
        conn.commit()
        user_id = cursor.lastrowid
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return dict(row)


def get_user_by_username_or_email(identifier: str) -> dict | None:
    """Find a user by either username or email (case-insensitive)."""
    cleaned = identifier.lower().strip()
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE username = ? OR email = ?",
            (cleaned, cleaned),
        ).fetchone()
        return dict(row) if row else None


def get_user_by_id(user_id: int) -> dict | None:
    """Find a user by primary key ID."""
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return dict(row) if row else None
