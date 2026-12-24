"""
Backend Step 3: FastAPI Application & API Routes
================================================
This file exposes 5 REST API endpoints (plus /health) so the Streamlit frontend
— or any other client — can call Gemini or Claude over HTTP.

How to start the backend (run from inside genai_chatbot/):
    uvicorn backend.main:app --reload

Interactive Swagger docs will be available automatically at:
    http://127.0.0.1:8000/docs
"""

import base64
from contextlib import asynccontextmanager
import logging
from pathlib import Path

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware

from backend import database
from backend.config import (
    ALLOWED_ORIGINS,
    ANTHROPIC_API_KEY,
    DEFAULT_CLAUDE_MODEL,
    DEFAULT_GEMINI_IMAGE_MODEL,
    DEFAULT_GEMINI_TEXT_MODEL,
    DEFAULT_GEMINI_TTS_MODEL,
    DEFAULT_MAX_TOKENS,
    GOOGLE_API_KEY,
    MAX_AUDIO_UPLOAD_BYTES,
    MAX_IMAGE_UPLOAD_BYTES,
    is_valid_key,
)
from backend.schemas import (
    HealthResponse,
    ImageToTextResponse,
    LoginRequest,
    LoginResponse,
    ProviderName,
    RegisterRequest,
    SpeechToTextResponse,
    TextToImageRequest,
    TextToImageResponse,
    TextToSpeechRequest,
    TextToSpeechResponse,
    TextToTextRequest,
    TextToTextResponse,
    UserProfile,
)
from backend.services import auth_service, claude_service, gemini_service

logger = logging.getLogger("uvicorn.error")

# ==============================================================================
# STEP 1: Create the FastAPI application & initialize SQLite on startup
# ==============================================================================
@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Automatically creates genai_chatbot/data/users.db and the users table on startup."""
    database.init_db()
    yield


app = FastAPI(
    title="Beginner Multimodal AI Chatbot API",
    description=(
        "FastAPI backend with SQLite user authentication (HTTP Basic Username/Password) "
        "supporting Gemini & Claude across 5 multimodal use cases."
    ),
    version="1.1.0",
    lifespan=lifespan,
)

# Restrict CORS to configured origins in .env (ALLOWED_ORIGINS); Streamlit calls server-side
if ALLOWED_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )


def _guess_audio_mime(filename: str | None) -> str:
    """Fallback MIME type detection based on file extension."""
    ext = Path(filename or "audio.wav").suffix.lower()
    return {
        ".wav": "audio/wav",
        ".mp3": "audio/mp3",
        ".m4a": "audio/mp4",
        ".ogg": "audio/ogg",
        ".flac": "audio/flac",
        ".aac": "audio/aac",
    }.get(ext, "audio/wav")


# ==============================================================================
# STEP 2: Health Check Endpoint (GET /health)
# ==============================================================================
@app.get("/health", response_model=HealthResponse, tags=["System"])
def health_check():
    """Confirm the API is running and show which providers & default models are configured."""
    return HealthResponse(
        status="ok",
        providers={
            "gemini": is_valid_key(GOOGLE_API_KEY),
            "claude": is_valid_key(ANTHROPIC_API_KEY),
        },
        defaults={
            "gemini_text_model": DEFAULT_GEMINI_TEXT_MODEL,
            "gemini_image_model": DEFAULT_GEMINI_IMAGE_MODEL,
            "gemini_tts_model": DEFAULT_GEMINI_TTS_MODEL,
            "claude_model": DEFAULT_CLAUDE_MODEL,
            "max_tokens": DEFAULT_MAX_TOKENS,
        },
    )


# ==============================================================================
# STEP 2b: User Authentication Endpoints (/api/auth/*)
# ==============================================================================
@app.post(
    "/api/auth/register",
    response_model=UserProfile,
    status_code=status.HTTP_201_CREATED,
    tags=["Auth"],
)
def api_register(req: RegisterRequest):
    """Register a new user in SQLite with a salted PBKDF2 password hash."""
    user = auth_service.register_user(
        username=req.username,
        email=req.email,
        full_name=req.full_name,
        password=req.password,
    )
    return UserProfile(**user)


@app.post("/api/auth/login", response_model=LoginResponse, tags=["Auth"])
def api_login(req: LoginRequest):
    """Verify username/email + password against SQLite and return the user profile."""
    user_row = auth_service.authenticate_user(
        identifier=req.identifier,
        password=req.password,
    )
    return LoginResponse(
        message="Login successful",
        user=UserProfile(**auth_service.to_public_profile(user_row)),
    )


@app.get("/api/auth/me", response_model=UserProfile, tags=["Auth"])
def api_me(current_user: dict = Depends(auth_service.get_current_user)):
    """Verify HTTP Basic credentials and return the currently logged-in user's profile."""
    return UserProfile(**current_user)


# ==============================================================================
# STEP 3: Use Case 1 - Text -> Text (POST /api/text-to-text) [Protected]
# ==============================================================================
@app.post("/api/text-to-text", response_model=TextToTextResponse, tags=["Use Cases"])
def api_text_to_text(
    req: TextToTextRequest,
    current_user: dict = Depends(auth_service.get_current_user),
):
    """Send chat messages to Gemini or Claude (requires login)."""
    try:
        messages = [msg.model_dump() for msg in req.messages]
        if req.provider == "gemini":
            model_used, reply = gemini_service.text_to_text(messages, model=req.model)
        else:
            model_used, reply = claude_service.text_to_text(
                messages, model=req.model, max_tokens=req.max_tokens
            )
        return TextToTextResponse(provider=req.provider, model=model_used, reply=reply)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Error in /api/text-to-text")
        raise HTTPException(status_code=500, detail=f"LLM error: {exc}") from exc


# ==============================================================================
# STEP 4: Use Case 2 - Text -> Image (POST /api/text-to-image)
# ==============================================================================
@app.post("/api/text-to-image", response_model=TextToImageResponse, tags=["Use Cases"])
def api_text_to_image(
    req: TextToImageRequest,
    current_user: dict = Depends(auth_service.get_current_user),
):
    """Generate a PNG image (Gemini) or SVG vector graphic (Claude) (requires login)."""
    try:
        if req.provider == "gemini":
            model_used, png_bytes = gemini_service.text_to_image(
                prompt=req.prompt, aspect_ratio=req.aspect_ratio, model=req.model
            )
            return TextToImageResponse(
                provider="gemini",
                model=model_used,
                media_type="image/png",
                image_base64=base64.b64encode(png_bytes).decode("utf-8"),
            )
        else:
            model_used, svg_code = claude_service.text_to_image(
                prompt=req.prompt, model=req.model, max_tokens=req.max_tokens
            )
            return TextToImageResponse(
                provider="claude",
                model=model_used,
                media_type="image/svg+xml",
                image_base64=base64.b64encode(svg_code.encode("utf-8")).decode("utf-8"),
                svg_code=svg_code,
            )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Error in /api/text-to-image")
        raise HTTPException(status_code=500, detail=f"Image generation error: {exc}") from exc


# ==============================================================================
# STEP 5: Use Case 3 - Image -> Text (POST /api/image-to-text)
# ==============================================================================
@app.post("/api/image-to-text", response_model=ImageToTextResponse, tags=["Use Cases"])
async def api_image_to_text(
    file: UploadFile = File(...),
    question: str = Form("Describe this image in detail."),
    provider: ProviderName = Form("gemini"),
    model: str | None = Form(None),
    max_tokens: int = Form(DEFAULT_MAX_TOKENS),
    current_user: dict = Depends(auth_service.get_current_user),
):
    """Accept an uploaded image file + question via multipart/form-data (requires login)."""
    try:
        image_bytes = await file.read()
        if not image_bytes:
            raise ValueError("Uploaded image file is empty.")
        if len(image_bytes) > MAX_IMAGE_UPLOAD_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"Image exceeds maximum allowed size of {MAX_IMAGE_UPLOAD_BYTES // (1024 * 1024)} MB.",
            )
        mime_type = file.content_type or "image/png"

        if provider == "gemini":
            model_used, answer = gemini_service.image_to_text(
                image_bytes=image_bytes,
                mime_type=mime_type,
                question=question,
                model=model,
            )
        else:
            model_used, answer = claude_service.image_to_text(
                image_bytes=image_bytes,
                mime_type=mime_type,
                question=question,
                model=model,
                max_tokens=max_tokens,
            )
        return ImageToTextResponse(provider=provider, model=model_used, answer=answer)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Error in /api/image-to-text")
        raise HTTPException(status_code=500, detail=f"Vision error: {exc}") from exc


# ==============================================================================
# STEP 6: Use Case 4 - Speech -> Text (POST /api/speech-to-text)
# ==============================================================================
@app.post("/api/speech-to-text", response_model=SpeechToTextResponse, tags=["Use Cases"])
async def api_speech_to_text(
    file: UploadFile = File(...),
    prompt: str = Form("Transcribe the audio word-for-word."),
    transcript_only: bool = Form(False),
    provider: ProviderName = Form("gemini"),
    model: str | None = Form(None),
    max_tokens: int = Form(DEFAULT_MAX_TOKENS),
    current_user: dict = Depends(auth_service.get_current_user),
):
    """Accept recorded/uploaded audio + instruction/custom query (requires login)."""
    try:
        audio_bytes = await file.read()
        if not audio_bytes:
            raise ValueError("Uploaded audio file is empty.")
        if len(audio_bytes) > MAX_AUDIO_UPLOAD_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"Audio exceeds maximum allowed size of {MAX_AUDIO_UPLOAD_BYTES // (1024 * 1024)} MB.",
            )
        mime_type = file.content_type or _guess_audio_mime(file.filename)

        if provider == "gemini":
            model_used, answer = gemini_service.speech_to_text(
                audio_bytes=audio_bytes,
                mime_type=mime_type,
                prompt=prompt,
                model=model,
            )
            return SpeechToTextResponse(
                provider="gemini", model=model_used, transcript=None, answer=answer
            )
        else:
            model_used, transcript, answer = claude_service.speech_to_text(
                audio_bytes=audio_bytes,
                prompt=prompt,
                transcript_only=transcript_only,
                model=model,
                max_tokens=max_tokens,
            )
            return SpeechToTextResponse(
                provider="claude",
                model=model_used,
                transcript=transcript,
                answer=answer,
            )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Error in /api/speech-to-text")
        raise HTTPException(status_code=500, detail=f"Speech processing error: {exc}") from exc


# ==============================================================================
# STEP 7: Use Case 5 - Text -> Speech (POST /api/text-to-speech)
# ==============================================================================
@app.post("/api/text-to-speech", response_model=TextToSpeechResponse, tags=["Use Cases"])
def api_text_to_speech(
    req: TextToSpeechRequest,
    current_user: dict = Depends(auth_service.get_current_user),
):
    """Convert text (or an LLM answer) into WAV or MP3 audio (requires login)."""
    try:
        if req.provider == "gemini":
            text_spoken, wav_bytes = gemini_service.text_to_speech(
                text=req.text,
                voice_name=req.voice_name,
                ask_llm_first=req.ask_llm_first,
                tts_model=req.tts_model,
                text_model=req.text_model,
            )
            return TextToSpeechResponse(
                provider="gemini",
                text_spoken=text_spoken,
                media_type="audio/wav",
                audio_base64=base64.b64encode(wav_bytes).decode("utf-8"),
            )
        else:
            text_spoken, mp3_bytes = claude_service.text_to_speech(
                text=req.text,
                language=req.language,
                ask_llm_first=req.ask_llm_first,
                model=req.text_model,
                max_tokens=req.max_tokens,
            )
            return TextToSpeechResponse(
                provider="claude",
                text_spoken=text_spoken,
                media_type="audio/mpeg",
                audio_base64=base64.b64encode(mp3_bytes).decode("utf-8"),
            )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Error in /api/text-to-speech")
        raise HTTPException(status_code=500, detail=f"Speech generation error: {exc}") from exc
