"""
Backend Service: Anthropic Claude (anthropic SDK)
=================================================
Pure Python functions for all 5 multimodal use cases using Claude.
  - Use Cases 1 & 3: Native Claude Text and Claude Vision
  - Use Case 2: Claude generates SVG vector graphics
  - Use Case 4: SpeechRecognition transcribes WAV audio -> Claude answers your query
  - Use Case 5: Optional Claude chatbot reply -> gTTS converts text to MP3
"""

import base64
import io
import re

from backend.config import DEFAULT_CLAUDE_MODEL, DEFAULT_MAX_TOKENS, get_claude_client


# ------------------------------------------------------------------------------
# Small Helper Functions
# ------------------------------------------------------------------------------
def _extract_text(response) -> str:
    """Extract plain text from Claude's response.content block list."""
    return "".join(
        block.text for block in response.content if getattr(block, "type", None) == "text"
    )


def _normalize_image_media_type(mime_type: str | None) -> str:
    """Claude Vision accepts: image/jpeg, image/png, image/gif, image/webp."""
    if not mime_type:
        return "image/png"
    mime = mime_type.lower().strip()
    if mime == "image/jpg":
        return "image/jpeg"
    if mime in {"image/jpeg", "image/png", "image/gif", "image/webp"}:
        return mime
    return "image/png"


def _extract_svg(text: str) -> str | None:
    """Pull the <svg>...</svg> element out of Claude's response."""
    match = re.search(r"<svg[\s\S]*?</svg>", text, re.IGNORECASE)
    return match.group(0) if match else None


# ------------------------------------------------------------------------------
# Use Case 1: Text -> Text
# ------------------------------------------------------------------------------
def text_to_text(
    messages: list[dict], model: str | None = None, max_tokens: int = DEFAULT_MAX_TOKENS
) -> tuple[str, str]:
    """Send multi-turn chat history to Claude and return (model_used, reply_text)."""
    client = get_claude_client()
    model_name = (model or DEFAULT_CLAUDE_MODEL).strip()

    response = client.messages.create(
        model=model_name,
        max_tokens=max_tokens,
        system="You are a helpful, friendly AI assistant.",
        messages=messages,
    )
    return model_name, _extract_text(response) or "Claude returned an empty response."


# ------------------------------------------------------------------------------
# Use Case 2: Text -> Image (SVG Vector Graphics)
# ------------------------------------------------------------------------------
def text_to_image(
    prompt: str, model: str | None = None, max_tokens: int = 2048
) -> tuple[str, str]:
    """Ask Claude to draw an SVG graphic and return (model_used, svg_code)."""
    client = get_claude_client()
    model_name = (model or DEFAULT_CLAUDE_MODEL).strip()

    response = client.messages.create(
        model=model_name,
        max_tokens=max(max_tokens, 2048),
        system=(
            "You are an expert SVG illustrator. Return ONLY valid, self-contained "
            'SVG code starting with <svg viewBox="0 0 600 400" xmlns="http://www.w3.org/2000/svg"> '
            "and ending with </svg>. Do not include explanations or markdown fences."
        ),
        messages=[{"role": "user", "content": f"Create a clean, colorful SVG for: {prompt}"}],
    )

    svg_code = _extract_svg(_extract_text(response))
    if not svg_code:
        raise RuntimeError("Claude did not return valid SVG code. Try a simpler prompt.")
    return model_name, svg_code


# ------------------------------------------------------------------------------
# Use Case 3: Image -> Text (Claude Vision)
# ------------------------------------------------------------------------------
def image_to_text(
    image_bytes: bytes,
    mime_type: str,
    question: str,
    model: str | None = None,
    max_tokens: int = DEFAULT_MAX_TOKENS,
) -> tuple[str, str]:
    """Send a base64 image + question to Claude Vision and return (model_used, answer_text)."""
    client = get_claude_client()
    model_name = (model or DEFAULT_CLAUDE_MODEL).strip()

    base64_image = base64.b64encode(image_bytes).decode("utf-8")
    media_type = _normalize_image_media_type(mime_type)

    response = client.messages.create(
        model=model_name,
        max_tokens=max_tokens,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": media_type,
                            "data": base64_image,
                        },
                    },
                    {"type": "text", "text": question},
                ],
            }
        ],
    )
    return model_name, _extract_text(response) or "No text response returned."


# ------------------------------------------------------------------------------
# Use Case 4: Speech -> Text (SpeechRecognition + Claude)
# ------------------------------------------------------------------------------
def speech_to_text(
    audio_bytes: bytes,
    prompt: str,
    transcript_only: bool = False,
    model: str | None = None,
    max_tokens: int = DEFAULT_MAX_TOKENS,
) -> tuple[str, str, str]:
    """
    Transcribe WAV audio with SpeechRecognition, then optionally send the transcript
    and user prompt to Claude. Returns (model_used, transcript, answer_text).
    """
    try:
        import speech_recognition as sr
    except ImportError as exc:
        raise RuntimeError(
            "SpeechRecognition is not installed. Run: pip install -r requirements.txt"
        ) from exc

    recognizer = sr.Recognizer()
    try:
        with sr.AudioFile(io.BytesIO(audio_bytes)) as source:
            audio_data = recognizer.record(source)
        transcript = recognizer.recognize_google(audio_data)
    except sr.UnknownValueError as exc:
        raise ValueError("Could not understand the audio. Please speak clearly and try again.") from exc
    except Exception as exc:
        raise RuntimeError(
            f"Audio transcription failed (make sure the file is a valid WAV file): {exc}"
        ) from exc

    model_name = (model or DEFAULT_CLAUDE_MODEL).strip()
    if transcript_only:
        return model_name, transcript, transcript

    client = get_claude_client()
    response = client.messages.create(
        model=model_name,
        max_tokens=max_tokens,
        messages=[
            {
                "role": "user",
                "content": (
                    f"Instruction: {prompt}\n\n"
                    f"Transcribed speech:\n{transcript}"
                ),
            }
        ],
    )
    return model_name, transcript, _extract_text(response) or "No response returned."


# ------------------------------------------------------------------------------
# Use Case 5: Text -> Speech (Optional Claude Reply + gTTS)
# ------------------------------------------------------------------------------
def text_to_speech(
    text: str,
    language: str = "en",
    ask_llm_first: bool = False,
    model: str | None = None,
    max_tokens: int = DEFAULT_MAX_TOKENS,
) -> tuple[str, bytes]:
    """Optionally ask Claude to answer first, then convert text into MP3 bytes using gTTS."""
    try:
        from gtts import gTTS
    except ImportError as exc:
        raise RuntimeError(
            "gTTS is not installed. Run: pip install -r requirements.txt"
        ) from exc

    text_to_speak = text.strip()
    model_name = (model or DEFAULT_CLAUDE_MODEL).strip()

    if ask_llm_first:
        client = get_claude_client()
        response = client.messages.create(
            model=model_name,
            max_tokens=max_tokens,
            system="Give a clear, concise, friendly answer in 2-3 sentences suitable for reading aloud.",
            messages=[{"role": "user", "content": text_to_speak}],
        )
        text_to_speak = _extract_text(response) or text_to_speak

    mp3_buffer = io.BytesIO()
    tts = gTTS(text=text_to_speak, lang=language)
    tts.write_to_fp(mp3_buffer)
    return text_to_speak, mp3_buffer.getvalue()
