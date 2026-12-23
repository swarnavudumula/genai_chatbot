"""
Beginner Multimodal AI Chatbot using Streamlit + Google Gen AI SDK (Gemini)
===========================================================================
This app demonstrates 5 core Generative AI use cases in one simple file:
  1. Text  -> Text   (Conversational chatbot with memory)
  2. Text  -> Image  (Generate images from a text prompt)
  3. Image -> Text   (Upload an image and ask questions about it)
  4. Speech -> Text  (Record or upload audio and transcribe / answer it)
  5. Text  -> Speech (Convert text or a chatbot reply into spoken audio)

How to run:
  1. Install libraries:  pip install -r requirements.txt
  2. Add GOOGLE_API_KEY to your .env file
  3. Run Streamlit:      streamlit run app.py
"""

# ==============================================================================
# STEP 1: Import the required Python libraries
# ==============================================================================
import base64                      # Decodes base64 data if an API returns text-encoded bytes
import io                          # Lets us handle image/audio bytes in memory (no temp files)
import os                          # Reads environment variables (API key, model names)
import wave                        # Wraps raw PCM audio into a standard .wav file for playback
from pathlib import Path           # Handles file paths cleanly on Windows, Mac, and Linux

import streamlit as st             # Builds the web interface
from dotenv import load_dotenv     # Loads key=value pairs from the .env file
from google import genai           # Official Google Gen AI library
from google.genai import types     # Configuration & multimodal data classes for Gemini
from PIL import Image              # Opens image bytes so Streamlit can display them


# ==============================================================================
# STEP 2: Load the .env file and connect to Google Gemini
# ==============================================================================
# Look for .env in this folder first; if not found, check the parent project folder.
CURRENT_DIR = Path(__file__).resolve().parent
LOCAL_ENV = CURRENT_DIR / ".env"
PARENT_ENV = CURRENT_DIR.parent / ".env"

if LOCAL_ENV.exists():
    load_dotenv(LOCAL_ENV)
elif PARENT_ENV.exists():
    load_dotenv(PARENT_ENV)
else:
    load_dotenv()  # Fallback: search default locations

# Read the API key from the environment (.env file)
API_KEY = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")

# Read model names from .env (with safe defaults if not specified in .env)
DEFAULT_TEXT_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.7-flash")
DEFAULT_IMAGE_MODEL = os.getenv("GEMINI_IMAGE_MODEL", "gemini-3.1-flash-image")
DEFAULT_TTS_MODEL = os.getenv("GEMINI_TTS_MODEL", "gemini-3.8-flash-tts")


def get_gemini_client() -> genai.Client:
    """Create and return a Google Gen AI client using the API key from .env."""
    if not API_KEY:
        st.error(
            "GOOGLE_API_KEY not found! Please create a `.env` file and add:\n\n"
            "`GOOGLE_API_KEY=your_actual_api_key`"
        )
        st.stop()  # Stop running the app until the key is configured
    # Use api_version="v1beta" because google-genai v3+ defaults to "v1",
    # and Text-to-Speech (speech_config) requires the v1beta endpoint.
    return genai.Client(
        api_key=API_KEY,
        http_options=types.HttpOptions(api_version="v1beta"),
    )


# ==============================================================================
# STEP 3: Small helper functions for audio and image bytes
# ==============================================================================
def decode_inline_bytes(data) -> bytes:
    """Ensure inline_data.data from Gemini is raw bytes (handles both bytes and base64 str)."""
    if isinstance(data, str):
        return base64.b64decode(data)
    return data


def ensure_wav_bytes(audio_bytes: bytes, sample_rate: int = 24000) -> bytes:
    """
    Make sure audio bytes are in playable WAV format.
    - If Gemini already returns a WAV file (starts with b'RIFF'), return it as-is.
    - If Gemini returns raw 16-bit PCM audio, wrap it in a WAV header using Python's wave module.
    """
    if audio_bytes[:4] == b"RIFF":
        return audio_bytes

    wav_buffer = io.BytesIO()
    with wave.open(wav_buffer, "wb") as wav_file:
        wav_file.setnchannels(1)          # Mono audio
        wav_file.setsampwidth(2)          # 16-bit audio = 2 bytes per sample
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(audio_bytes)
    return wav_buffer.getvalue()


def get_audio_mime_type(filename: str) -> str:
    """Guess the MIME type from an uploaded audio filename."""
    ext = Path(filename).suffix.lower()
    mime_map = {
        ".wav": "audio/wav",
        ".mp3": "audio/mp3",
        ".m4a": "audio/mp4",
        ".ogg": "audio/ogg",
        ".flac": "audio/flac",
        ".aac": "audio/aac",
    }
    return mime_map.get(ext, "audio/wav")


# ==============================================================================
# STEP 4: Use Case 1 - Text to Text (Conversational Chatbot)
# ==============================================================================
def render_text_to_text(client: genai.Client, model_name: str):
    st.header("1. Text -> Text Chatbot")
    st.caption("Ask questions and have a multi-turn conversation. Gemini remembers earlier messages!")

    # Initialize chat history in Streamlit's session_state (persists across clicks)
    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = []

    # Button to start a fresh conversation
    if st.button("Clear Chat History"):
        st.session_state.chat_messages = []
        st.rerun()

    # Step 4a: Display all previous messages in the chat window
    for msg in st.session_state.chat_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Step 4b: Wait for the user to type a new message
    user_prompt = st.chat_input("Type your message here...")

    if user_prompt:
        # Save and show the user's message immediately
        st.session_state.chat_messages.append({"role": "user", "content": user_prompt})
        with st.chat_message("user"):
            st.markdown(user_prompt)

        # Convert our simple chat history into Gemini's expected Content format
        # Note: Gemini uses the role name "model" for assistant replies.
        gemini_history = [
            types.Content(
                role="model" if m["role"] == "assistant" else "user",
                parts=[types.Part(text=m["content"])],
            )
            for m in st.session_state.chat_messages
        ]

        # Step 4c: Send the full conversation to Gemini and show the reply
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    response = client.models.generate_content(
                        model=model_name,
                        contents=gemini_history,
                        config=types.GenerateContentConfig(
                            system_instruction="You are a helpful, friendly AI assistant.",
                            temperature=0,
                        ),
                    )
                    reply_text = response.text or "I could not generate a response."
                    st.markdown(reply_text)
                    st.session_state.chat_messages.append(
                        {"role": "assistant", "content": reply_text}
                    )
                except Exception as exc:
                    st.error(f"Error calling Gemini: {exc}")


# ==============================================================================
# STEP 5: Use Case 2 - Text to Image (Image Generation)
# ==============================================================================
def render_text_to_image(client: genai.Client, model_name: str):
    st.header("2. Text -> Image Generator")
    st.caption("Describe an image in words and let Gemini draw it for you.")

    prompt = st.text_area(
        "Describe the image you want to generate:",
        placeholder="Example: A cozy study desk with a glowing laptop, coffee mug, and rainy window at night, watercolor style",
        height=100,
    )
    aspect_ratio = st.selectbox("Aspect Ratio", ["1:1", "16:9", "9:16", "4:3", "3:4"])

    if st.button("Generate Image", type="primary"):
        if not prompt.strip():
            st.warning("Please enter an image description first.")
            return

        with st.spinner("Generating image..."):
            try:
                # Ask Gemini specifically for IMAGE output using response_modalities
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_modalities=["IMAGE"],
                        image_config=types.ImageConfig(aspect_ratio=aspect_ratio),
                    ),
                )

                # Extract the image bytes from the response parts
                image_bytes = None
                for candidate in response.candidates or []:
                    for part in candidate.content.parts or []:
                        if part.inline_data and part.inline_data.data:
                            image_bytes = decode_inline_bytes(part.inline_data.data)
                            break

                if image_bytes:
                    image = Image.open(io.BytesIO(image_bytes))
                    st.image(image, caption=prompt, width="stretch")
                    st.download_button(
                        label="Download Image (PNG)",
                        data=image_bytes,
                        file_name="generated_image.png",
                        mime="image/png",
                    )
                else:
                    st.warning("No image was returned. Try rephrasing your prompt.")
            except Exception as exc:
                st.error(f"Error generating image: {exc}")


# ==============================================================================
# STEP 6: Use Case 3 - Image to Text (Vision / Image Understanding)
# ==============================================================================
def render_image_to_text(client: genai.Client, model_name: str):
    st.header("3. Image -> Text (Vision)")
    st.caption("Upload any image and ask Gemini to describe it, read text from it, or answer questions.")

    uploaded_image = st.file_uploader(
        "Upload an image", type=["png", "jpg", "jpeg", "webp"]
    )

    if uploaded_image is not None:
        # Show the uploaded image on screen
        st.image(uploaded_image, caption="Uploaded Image", width="stretch")

        question = st.text_input(
            "What would you like to ask about this image?",
            value="Describe this image in detail.",
        )

        if st.button("Analyze Image", type="primary"):
            with st.spinner("Analyzing image..."):
                try:
                    # Read raw bytes from the uploaded file
                    image_bytes = uploaded_image.getvalue()
                    mime_type = uploaded_image.type or "image/png"

                    # Package the image bytes as a Gemini Part and send it alongside the text question
                    image_part = types.Part.from_bytes(
                        data=image_bytes, mime_type=mime_type
                    )
                    response = client.models.generate_content(
                        model=model_name,
                        contents=[image_part, question],
                    )

                    st.subheader("Gemini's Answer")
                    st.markdown(response.text or "No text response returned.")
                except Exception as exc:
                    st.error(f"Error analyzing image: {exc}")


# ==============================================================================
# STEP 7: Use Case 4 - Speech to Text (Audio Transcription & Voice Q&A)
# ==============================================================================
def render_speech_to_text(client: genai.Client, model_name: str):
    st.header("4. Speech -> Text")
    st.caption("Record your voice with your microphone OR upload an audio file.")

    input_method = st.radio(
        "Choose audio source:",
        ["Record with Microphone", "Upload Audio File"],
        horizontal=True,
    )

    audio_bytes = None
    mime_type = "audio/wav"

    if input_method == "Record with Microphone":
        recorded_audio = st.audio_input("Click the microphone to record your voice")
        if recorded_audio is not None:
            audio_bytes = recorded_audio.getvalue()
            mime_type = "audio/wav"
    else:
        uploaded_audio = st.file_uploader(
            "Upload an audio file", type=["wav", "mp3", "m4a", "ogg", "flac"]
        )
        if uploaded_audio is not None:
            audio_bytes = uploaded_audio.getvalue()
            mime_type = uploaded_audio.type or get_audio_mime_type(uploaded_audio.name)

    if audio_bytes is not None:
        # Let the user listen back to their audio
        st.audio(audio_bytes, format=mime_type)

        task = st.selectbox(
            "What should Gemini do with this speech?",
            [
                "Transcribe the audio word-for-word.",
                "Transcribe the audio and summarize the key points.",
                "Listen to the spoken question and answer it.",
                "Ask a custom query about the audio",
            ],
        )

        # If the user wants to ask their own query about the audio, show a text box
        prompt_to_send = task
        if task == "Ask a custom query about the audio":
            custom_query = st.text_input(
                "Enter your query about this audio:",
                placeholder="Example: Translate this speech to Hindi, or list the action items mentioned.",
            )
            prompt_to_send = custom_query.strip()

        if st.button("Submit", type="primary"):
            if not prompt_to_send:
                st.warning("Please enter your query first.")
                return

            with st.spinner("Listening and processing audio..."):
                try:
                    # Send audio bytes directly to Gemini as a multimodal Part
                    audio_part = types.Part.from_bytes(
                        data=audio_bytes, mime_type=mime_type
                    )
                    response = client.models.generate_content(
                        model=model_name,
                        contents=[audio_part, prompt_to_send],
                    )

                    st.subheader("Result")
                    st.markdown(response.text or "Could not understand the audio.")
                except Exception as exc:
                    st.error(f"Error processing speech: {exc}")


# ==============================================================================
# STEP 8: Use Case 5 - Text to Speech (Voice Generation)
# ==============================================================================
def render_text_to_speech(client: genai.Client, tts_model: str, text_model: str):
    st.header("5. Text -> Speech")
    st.caption("Type any text and let Gemini speak it aloud using natural prebuilt voices.")

    text_input = st.text_area(
        "Enter text to speak:",
        value="Hello! Welcome to your beginner multimodal AI chatbot powered by Google Gemini and Streamlit.",
        height=120,
    )

    # Optional chatbot mode: ask Gemini first, then speak its answer!
    ask_gemini_first = st.checkbox(
        "Chatbot mode: Ask Gemini to answer my text first, then read the answer aloud"
    )

    voice_name = st.selectbox(
        "Choose a Voice",
        ["Kore", "Puck", "Charon", "Fenrir", "Zephyr", "Veda"],
        help="Prebuilt Gemini TTS voices.",
    )

    if st.button("Generate Speech", type="primary"):
        if not text_input.strip():
            st.warning("Please enter some text first.")
            return

        with st.spinner("Generating audio..."):
            try:
                text_to_speak = text_input.strip()

                # Optional Step 8a: If chatbot mode is checked, get a text answer first
                if ask_gemini_first:
                    chat_reply = client.models.generate_content(
                        model=text_model,
                        contents=text_to_speak,
                        config=types.GenerateContentConfig(
                            system_instruction="Give a concise, friendly answer in 2-3 sentences."
                        ),
                    )
                    text_to_speak = chat_reply.text or text_to_speak
                    st.subheader("Gemini's Text Reply")
                    st.markdown(text_to_speak)

                # Step 8b: Convert the text into audio using Gemini TTS
                tts_response = client.models.generate_content(
                    model=tts_model,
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

                # Extract raw audio bytes from the response
                audio_bytes = None
                for candidate in tts_response.candidates or []:
                    for part in candidate.content.parts or []:
                        if part.inline_data and part.inline_data.data:
                            audio_bytes = decode_inline_bytes(part.inline_data.data)
                            break

                if audio_bytes:
                    wav_bytes = ensure_wav_bytes(audio_bytes)
                    st.subheader("Generated Speech")
                    st.audio(wav_bytes, format="audio/wav")
                    st.download_button(
                        label="Download Audio (WAV)",
                        data=wav_bytes,
                        file_name="gemini_speech.wav",
                        mime="audio/wav",
                    )
                else:
                    st.warning("No audio was returned by the model.")
            except Exception as exc:
                st.error(f"Error generating speech: {exc}")


# ==============================================================================
# STEP 9: Main App Layout & Sidebar Navigation
# ==============================================================================
def main():
    st.set_page_config(
        page_title="Gemini Multimodal Chatbot",
        page_icon="🤖",
        layout="wide",
    )

    st.title("🤖 Beginner Gemini Multimodal Chatbot")

    # Initialize the Google Gemini client from .env
    client = get_gemini_client()

    # Sidebar menu to switch between the 5 use cases
    st.sidebar.title("Navigation")
    selected_mode = st.sidebar.radio(
        "Choose a Use Case:",
        [
            "1. Text -> Text",
            "2. Text -> Image",
            "3. Image -> Text",
            "4. Speech -> Text",
            "5. Text -> Speech",
        ],
    )

    # Show active models in the sidebar so beginners can see (or tweak) what is being called
    st.sidebar.divider()
    st.sidebar.subheader("Model Settings")
    text_model = st.sidebar.text_input("Text / Vision / Audio Model", value=DEFAULT_TEXT_MODEL)
    image_model = st.sidebar.text_input("Image Generation Model", value=DEFAULT_IMAGE_MODEL)
    tts_model = st.sidebar.text_input("Text-to-Speech Model", value=DEFAULT_TTS_MODEL)

    # Route to the selected page
    if selected_mode == "1. Text -> Text":
        render_text_to_text(client, text_model)
    elif selected_mode == "2. Text -> Image":
        render_text_to_image(client, image_model)
    elif selected_mode == "3. Image -> Text":
        render_image_to_text(client, text_model)
    elif selected_mode == "4. Speech -> Text":
        render_speech_to_text(client, text_model)
    elif selected_mode == "5. Text -> Speech":
        render_text_to_speech(client, tts_model, text_model)
    else:
        st.error('Wrong Choice.. Please change it..')


# Standard Python entry point
if __name__ == "__main__":
    main()
