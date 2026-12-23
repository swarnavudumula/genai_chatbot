"""
Backend Service: User Authentication & Authorization (SQLite + HTTP Basic Auth)
=============================================================================
Handles:
  1. Salted PBKDF2-HMAC-SHA256 password hashing (Python stdlib, never plaintext)
  2. User registration & login against SQLite (backend/database.py)
  3. FastAPI `HTTPBasic` dependency (`Depends(get_current_user)`)
     -> In Swagger UI (/docs), clicking Authorize shows simple Username + Password!
     -> Protects all 5 chatbot APIs (returns HTTP 401 if unauthenticated).
"""

import hashlib
import hmac
import secrets
import sqlite3

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from backend import database

# Password hashing parameters (OWASP-recommended PBKDF2-SHA256)
_PBKDF2_ITERATIONS = 200_000

# Standard Username + Password authentication scheme for Swagger /docs and API calls
basic_scheme = HTTPBasic(auto_error=False)


# ==============================================================================
# STEP 1: Password Hashing & Verification (never store plain-text passwords!)
# ==============================================================================
def hash_password(password: str) -> str:
    """Hash a password with a random 16-byte salt using PBKDF2-HMAC-SHA256."""
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        _PBKDF2_ITERATIONS,
    )
    return f"{salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a candidate password against a stored `salt$hash` string."""
    if "$" not in stored_hash:
        return False
    salt, expected_hex = stored_hash.split("$", 1)
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        _PBKDF2_ITERATIONS,
    )
    return hmac.compare_digest(dk.hex(), expected_hex)


# ==============================================================================
# STEP 2: Public User Operations (Register & Login)
# ==============================================================================
def to_public_profile(user_row: dict) -> dict:
    """Strip password_hash before returning a user object in any API response."""
    return {
        "id": user_row["id"],
        "username": user_row["username"],
        "email": user_row["email"],
        "full_name": user_row["full_name"],
        "role": user_row["role"],
        "created_at": user_row["created_at"],
    }


def register_user(username: str, email: str, full_name: str, password: str) -> dict:
    """Validate uniqueness, hash password, and store a new user in SQLite."""
    cleaned_email = email.strip().lower()
    if "@" not in cleaned_email or "." not in cleaned_email.split("@")[-1]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please enter a valid email address.",
        )

    pw_hash = hash_password(password)
    try:
        user_row = database.create_user(
            username=username,
            email=cleaned_email,
            full_name=full_name,
            password_hash=pw_hash,
        )
    except sqlite3.IntegrityError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username or email is already registered. Please choose another or log in.",
        ) from exc

    return to_public_profile(user_row)


def authenticate_user(identifier: str, password: str) -> dict:
    """Verify username/email + password against SQLite and return the user row (or 401)."""
    user_row = database.get_user_by_username_or_email(identifier)
    if not user_row or not verify_password(password, user_row["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password.",
            headers={"WWW-Authenticate": "Basic"},
        )
    if not user_row.get("is_active", 1):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This user account is disabled.",
        )
    return user_row


# ==============================================================================
# STEP 3: FastAPI Authorization Dependency (Username + Password Basic Auth)
# ==============================================================================
def get_current_user(
    credentials: HTTPBasicCredentials | None = Depends(basic_scheme),
) -> dict:
    """
    FastAPI dependency injected into every protected endpoint:
      1. Reads standard HTTP Basic Auth (Username & Password).
      2. Verifies credentials against the SQLite `users` table.
      3. Returns the logged-in user's profile or raises HTTP 401 Unauthorized.
    """
    if credentials is None or not credentials.username or not credentials.password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please log in with your username and password.",
            headers={"WWW-Authenticate": "Basic"},
        )

    user_row = authenticate_user(credentials.username, credentials.password)
    return to_public_profile(user_row)
