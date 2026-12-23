"""
Backend Service: Google Gemini (google-genai SDK)
=================================================
Pure Python functions for all 5 multimodal use cases using Gemini.
Notice: ZERO Streamlit code here — this module only talks to Google Gemini!
"""

import base64
import io
import wave

from google.genai import types

from backend.config import (
    DEFAULT_GEMINI_IMAGE_MODEL,
    DEFAULT_GEMINI_TEXT_MODEL,
    DEFAULT_GEMINI_TTS_MODEL,
    get_gemini_client,
)


# ------------------------------------------------------------------------------
# Small Helper Functions
# ------------------------------------------------------------------------------
def _decode_inline_bytes(data) -> bytes:
    """Ensure inline_data.data from Gemini is raw bytes (handles bytes or base64 str)."""
    if isinstance(data, str):
        return base64.b64decode(data)
    return data


def _ensure_wav_bytes(audio_bytes: bytes, sample_rate: int = 24000) -> bytes:
    """Wrap raw 16-bit PCM audio in a standard WAV header if it is not already WAV."""
    if audio_bytes[:4] == b"RIFF":
        return audio_bytes

    wav_buffer = io.BytesIO()
    with wave.open(wav_buffer, "wb") as wav_file:
        wav_file.setnchannels(1)          # Mono
        wav_file.setsampwidth(2)          # 16-bit PCM = 2 bytes per sample
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(audio_bytes)
    return wav_buffer.getvalue()


# ------------------------------------------------------------------------------
# Use Case 1: Text -> Text
# ------------------------------------------------------------------------------
def text_to_text(messages: list[dict], model: str | None = None) -> tuple[str, str]:
    """Send multi-turn chat history to Gemini and return (model_used, reply_text)."""
    client = get_gemini_client()
    model_name = (model or DEFAULT_GEMINI_TEXT_MODEL).strip()

    # Gemini calls the assistant role "model"
    gemini_history = [
        types.Content(
            role="model" if m["role"] == "assistant" else "user",
            parts=[types.Part(text=m["content"])],
        )
        for m in messages
    ]

    response = client.models.generate_content(
        model=model_name,
        contents=gemini_history,
        config=types.GenerateContentConfig(
            system_instruction="You are a helpful, friendly AI assistant.",
            temperature=0.7,
        ),
    )
    reply_text = response.text or "I could not generate a response."
    return model_name, reply_text


# ------------------------------------------------------------------------------
# Use Case 2: Text -> Image
# ------------------------------------------------------------------------------
def text_to_image(
    prompt: str, aspect_ratio: str = "1:1", model: str | None = None
) -> tuple[str, bytes]:
    """Generate a PNG image from a text prompt using Gemini and return (model_used, png_bytes)."""
    client = get_gemini_client()
    model_name = (model or DEFAULT_GEMINI_IMAGE_MODEL).strip()

    response = client.models.generate_content(
        model=model_name,
        contents=prompt,
        config=types.GenerateContentConfig(
            # Including both TEXT and IMAGE matches Google's recommended config for
            # gemini-3.1-flash-image and lets Gemini explain if it cannot draw the prompt.
            response_modalities=["TEXT", "IMAGE"],
            image_config=types.ImageConfig(aspect_ratio=aspect_ratio),
        ),
    )

    fallback_image: bytes | None = None
    text_notes: list[str] = []
    finish_reasons: list[str] = []

    for candidate in response.candidates or []:
        if getattr(candidate, "finish_reason", None):
            finish_reasons.append(str(candidate.finish_reason))
        if not candidate.content:
            continue
        for part in candidate.content.parts or []:
            is_thought = bool(getattr(part, "thought", False))
            if part.inline_data and part.inline_data.data:
                img_bytes = _decode_inline_bytes(part.inline_data.data)
                if not is_thought:
                    return model_name, img_bytes
                fallback_image = img_bytes
            elif part.text and not is_thought:
                text_notes.append(part.text.strip())

    if fallback_image:
        return model_name, fallback_image

    # Build a clear, beginner-friendly explanation of WHY Gemini did not return an image
    details: list[str] = []
    prompt_feedback = getattr(response, "prompt_feedback", None)
    if prompt_feedback and getattr(prompt_feedback, "block_reason", None):
        details.append(f"block_reason={prompt_feedback.block_reason}")
    if finish_reasons:
        details.append(f"finish_reason={', '.join(finish_reasons)}")
    if text_notes:
        details.append(f"model_message={' '.join(text_notes)}")

    reason_str = f" ({'; '.join(details)})" if details else ""
    raise ValueError(
        f"No image was returned by {model_name}{reason_str}. "
        "Try a descriptive visual prompt (e.g. 'A red coffee mug on a wooden desk, studio photo')."
    )


# ------------------------------------------------------------------------------
# Use Case 3: Image -> Text
# ------------------------------------------------------------------------------
def image_to_text(
    image_bytes: bytes, mime_type: str, question: str, model: str | None = None
) -> tuple[str, str]:
    """Send an image + question to Gemini Vision and return (model_used, answer_text)."""
    client = get_gemini_client()
    model_name = (model or DEFAULT_GEMINI_TEXT_MODEL).strip()

    image_part = types.Part.from_bytes(data=image_bytes, mime_type=mime_type or "image/png")
    response = client.models.generate_content(
        model=model_name,
        contents=[image_part, question],
    )
    return model_name, response.text or "No text response returned."


# ------------------------------------------------------------------------------
# Use Case 4: Speech -> Text
# ------------------------------------------------------------------------------
def speech_to_text(
    audio_bytes: bytes, mime_type: str, prompt: str, model: str | None = None
) -> tuple[str, str]:
    """Send audio bytes + instruction/query to Gemini and return (model_used, result_text)."""
    client = get_gemini_client()
    model_name = (model or DEFAULT_GEMINI_TEXT_MODEL).strip()

    audio_part = types.Part.from_bytes(data=audio_bytes, mime_type=mime_type or "audio/wav")
    response = client.models.generate_content(
        model=model_name,
        contents=[audio_part, prompt],
    )
    return model_name, response.text or "Could not understand the audio."


# ------------------------------------------------------------------------------
# Use Case 5: Text -> Speech
# ------------------------------------------------------------------------------
def text_to_speech(
    text: str,
    voice_name: str = "Kore",
    ask_llm_first: bool = False,
    tts_model: str | None = None,
    text_model: str | None = None,
) -> tuple[str, bytes]:
    """Convert text (or a Gemini reply) into playable WAV bytes and return (text_spoken, wav_bytes)."""
    client = get_gemini_client()
    chosen_tts_model = (tts_model or DEFAULT_GEMINI_TTS_MODEL).strip()
    chosen_text_model = (text_model or DEFAULT_GEMINI_TEXT_MODEL).strip()

    text_to_speak = text.strip()

    # Optional chatbot mode: ask Gemini first, then read its answer aloud
    if ask_llm_first:
        chat_reply = client.models.generate_content(
            model=chosen_text_model,
            contents=text_to_speak,
            config=types.GenerateContentConfig(
                system_instruction="Give a concise, friendly answer in 2-3 sentences."
            ),
        )
        text_to_speak = chat_reply.text or text_to_speak

    tts_response = client.models.generate_content(
        model=chosen_tts_model,
        contents=text_to_speak,
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                        voice_name=voice_name
                    )
                )
            ),
        ),
    )

    for candidate in tts_response.candidates or []:
        if not candidate.content:
            continue
        for part in candidate.content.parts or []:
            if part.inline_data and part.inline_data.data:
                raw_audio = _decode_inline_bytes(part.inline_data.data)
                return text_to_speak, _ensure_wav_bytes(raw_audio)

    raise RuntimeError("No audio was returned by the Gemini TTS model.")
