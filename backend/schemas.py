"""
Backend Step 2: Request & Response Schemas (Pydantic Models)
============================================================
FastAPI uses these Pydantic classes to:
  1. Automatically validate incoming JSON requests (rejecting bad data with HTTP 422)
  2. Automatically generate interactive API documentation at http://127.0.0.1:8000/docs
"""

from typing import Literal

from pydantic import BaseModel, Field

# Supported LLM providers
ProviderName = Literal["gemini", "claude"]


# ------------------------------------------------------------------------------
# Health Check
# ------------------------------------------------------------------------------
class HealthResponse(BaseModel):
    status: str
    providers: dict[str, bool]
    defaults: dict[str, str | int]


# ------------------------------------------------------------------------------
# User Authentication & Authorization
# ------------------------------------------------------------------------------
class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=32, pattern=r"^[a-zA-Z0-9_.-]+$")
    email: str = Field(min_length=5, max_length=120)
    full_name: str = Field(min_length=2, max_length=80)
    password: str = Field(min_length=6, max_length=128)


class LoginRequest(BaseModel):
    identifier: str = Field(
        min_length=3,
        max_length=120,
        description="Username or email address",
    )
    password: str = Field(min_length=1, max_length=128)


class UserProfile(BaseModel):
    id: int
    username: str
    email: str
    full_name: str
    role: str
    created_at: str


class LoginResponse(BaseModel):
    message: str = "Login successful"
    user: UserProfile


# ------------------------------------------------------------------------------
# Use Case 1: Text -> Text
# ------------------------------------------------------------------------------
class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1)


class TextToTextRequest(BaseModel):
    provider: ProviderName = "gemini"
    model: str | None = None
    messages: list[ChatMessage] = Field(min_length=1)
    max_tokens: int = Field(default=1024, ge=64, le=8192)


class TextToTextResponse(BaseModel):
    provider: ProviderName
    model: str
    reply: str


# ------------------------------------------------------------------------------
# Use Case 2: Text -> Image
# ------------------------------------------------------------------------------
class TextToImageRequest(BaseModel):
    provider: ProviderName = "gemini"
    model: str | None = None
    prompt: str = Field(min_length=1)
    aspect_ratio: str = "1:1"
    max_tokens: int = Field(default=2048, ge=256, le=8192)


class TextToImageResponse(BaseModel):
    provider: ProviderName
    model: str
    media_type: str               # "image/png" (Gemini) or "image/svg+xml" (Claude)
    image_base64: str             # Base64-encoded image bytes so JSON can carry it easily
    svg_code: str | None = None   # Populated when Claude returns SVG markup


# ------------------------------------------------------------------------------
# Use Case 3: Image -> Text
# ------------------------------------------------------------------------------
class ImageToTextResponse(BaseModel):
    provider: ProviderName
    model: str
    answer: str


# ------------------------------------------------------------------------------
# Use Case 4: Speech -> Text
# ------------------------------------------------------------------------------
class SpeechToTextResponse(BaseModel):
    provider: ProviderName
    model: str
    transcript: str | None = None   # Separate transcript when using Claude + SpeechRecognition
    answer: str


# ------------------------------------------------------------------------------
# Use Case 5: Text -> Speech
# ------------------------------------------------------------------------------
class TextToSpeechRequest(BaseModel):
    provider: ProviderName = "gemini"
    text: str = Field(min_length=1)
    tts_model: str | None = None
    text_model: str | None = None
    voice_name: str = "Kore"        # Used by Gemini TTS
    language: str = "en"            # Used by Claude + gTTS
    ask_llm_first: bool = False
    max_tokens: int = Field(default=1024, ge=64, le=4096)


class TextToSpeechResponse(BaseModel):
    provider: ProviderName
    text_spoken: str
    media_type: str                 # "audio/wav" (Gemini) or "audio/mpeg" (Claude + gTTS)
    audio_base64: str               # Base64-encoded audio bytes
