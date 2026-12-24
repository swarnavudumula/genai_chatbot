"""
Backend Step 1: Configuration & LLM Client Helpers
===================================================
This file is the ONLY place that reads secrets from the .env file.
The Streamlit frontend never sees your API keys!
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# ==============================================================================
# Load .env from genai_chatbot/.env first, or fall back to workspace root .env
# ==============================================================================
BACKEND_DIR = Path(__file__).resolve().parent        # genai_chatbot/backend
PROJECT_DIR = BACKEND_DIR.parent                     # genai_chatbot
WORKSPACE_DIR = PROJECT_DIR.parent                   # genai-bootcamp

LOCAL_ENV = PROJECT_DIR / ".env"
PARENT_ENV = WORKSPACE_DIR / ".env"

if LOCAL_ENV.exists():
    load_dotenv(LOCAL_ENV)
elif PARENT_ENV.exists():
    load_dotenv(PARENT_ENV)
else:
    load_dotenv()

# ==============================================================================
# API Keys (stored safely on the backend only)
# ==============================================================================
GOOGLE_API_KEY = (os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY") or "").strip()
ANTHROPIC_API_KEY = (os.getenv("ANTHROPIC_API_KEY") or "").strip()

# ==============================================================================
# Default Model Names (can be changed in .env or overridden from the frontend)
# ==============================================================================
DEFAULT_GEMINI_TEXT_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.7-flash")
DEFAULT_GEMINI_IMAGE_MODEL = os.getenv("GEMINI_IMAGE_MODEL", "gemini-3.1-flash-image")
DEFAULT_GEMINI_TTS_MODEL = os.getenv("GEMINI_TTS_MODEL", "gemini-3.8-flash-tts")

DEFAULT_CLAUDE_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5")
DEFAULT_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "1024"))

# ==============================================================================
# Server, CORS & Upload Safety Limits
# ==============================================================================
# Comma-separated browser origins allowed via CORS (Streamlit calls server-side via requests)
_raw_origins = os.getenv("ALLOWED_ORIGINS", "").strip()
ALLOWED_ORIGINS = [origin.strip() for origin in _raw_origins.split(",") if origin.strip()]

MAX_IMAGE_UPLOAD_BYTES = int(os.getenv("MAX_IMAGE_UPLOAD_MB", "10")) * 1024 * 1024
MAX_AUDIO_UPLOAD_BYTES = int(os.getenv("MAX_AUDIO_UPLOAD_MB", "25")) * 1024 * 1024

# ==============================================================================
# SQLite Database Settings
# ==============================================================================
_raw_db_path = os.getenv("SQLITE_DB_PATH", "data/users.db").strip()
SQLITE_DB_PATH = (
    Path(_raw_db_path)
    if Path(_raw_db_path).is_absolute()
    else (PROJECT_DIR / _raw_db_path)
)


def is_valid_key(value: str) -> bool:
    """Return True if an API key is present and not a placeholder value."""
    return bool(value) and not value.startswith("your_")


def get_gemini_client():
    """Create and return a Google Gen AI client configured for v1beta."""
    if not is_valid_key(GOOGLE_API_KEY):
        raise ValueError(
            "GOOGLE_API_KEY is missing or still a placeholder in genai_chatbot/.env."
        )
    from google import genai
    from google.genai import types

    # Use api_version="v1beta" because google-genai v3+ defaults to "v1",
    # while Text-to-Speech (speech_config) requires the v1beta endpoint.
    return genai.Client(
        api_key=GOOGLE_API_KEY,
        http_options=types.HttpOptions(api_version="v1beta"),
    )


def get_claude_client():
    """Create and return an Anthropic Claude client."""
    if not is_valid_key(ANTHROPIC_API_KEY):
        raise ValueError(
            "ANTHROPIC_API_KEY is missing or still a placeholder in genai_chatbot/.env."
        )
    import anthropic

    return anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
