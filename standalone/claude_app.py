"""
Beginner Multimodal AI Chatbot using Streamlit + Anthropic Python SDK (Claude)
==============================================================================
This app mirrors app.py (Gemini), rewritten with the official Anthropic library
so you can compare Gemini and Claude side by side:

  1. Text   -> Text   (Native Claude multi-turn chatbot with memory)
  2. Text   -> Image  (Claude generates SVG vector images — explained below!)
  3. Image  -> Text   (Native Claude Vision: upload an image and ask questions)
  4. Speech -> Text   (SpeechRecognition transcribes audio -> Claude answers your query)
  5. Text   -> Speech (Optional Claude chatbot reply -> gTTS converts text to MP3)

Why are Use Cases 2, 4, and 5 handled differently than Gemini?
  Claude natively supports Text and Vision (Image input), but does NOT have
  built-in raster image generation, audio input, or text-to-speech endpoints.
  This beginner app shows the real-world pattern: use Claude for intelligence
  and pair it with SVG / lightweight speech helper libraries!

How to run:
  1. Install libraries:  pip install -r requirements.txt
  2. Add ANTHROPIC_API_KEY to your .env file
  3. Run Streamlit:      streamlit run claude_app.py
"""

# ==============================================================================
# STEP 1: Import the required Python libraries
# ==============================================================================
import base64                          # Encodes uploaded images to base64 for Claude Vision
import io                              # Handles audio bytes in memory (no temp files)
import os                              # Reads environment variables from .env
import re                              # Extracts <svg>...</svg> markup from Claude's reply
from pathlib import Path               # Handles file paths cleanly on Windows/Mac/Linux

import anthropic                       # Official Anthropic Python SDK for Claude
import streamlit as st                 # Builds the web interface
import streamlit.components.v1 as components  # Renders generated SVG graphics cleanly
from dotenv import load_dotenv         # Loads key=value pairs from the .env file


# ==============================================================================
# STEP 2: Load the .env file and connect to Anthropic Claude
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

# Read the Claude API key and model name from the .env file
API_KEY = os.getenv("ANTHROPIC_API_KEY")
DEFAULT_CLAUDE_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5")
DEFAULT_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "1024"))


def get_claude_client() -> anthropic.Anthropic:
    """Create and return an Anthropic client using ANTHROPIC_API_KEY from .env."""
    if not API_KEY or API_KEY.strip() == "your_anthropic_api_key_here":
        st.error(
            "ANTHROPIC_API_KEY not found (or still using placeholder)!\n\n"
            "Open `genai_chatbot/.env` and set:\n\n"
            "`ANTHROPIC_API_KEY=sk-ant-...`"
        )
        st.stop()
    return anthropic.Anthropic(api_key=API_KEY)


# ==============================================================================
# STEP 3: Small helper functions
# ==============================================================================
def extract_text(response) -> str:
    """Extract plain text from Claude's response.content block list."""
    return "".join(
        block.text for block in response.content if getattr(block, "type", None) == "text"
    )


def normalize_image_media_type(mime_type: str | None) -> str:
    """Claude Vision accepts: image/jpeg, image/png, image/gif, image/webp."""
    if not mime_type:
        return "image/png"
    mime = mime_type.lower().strip()
    if mime == "image/jpg":
        return "image/jpeg"
    if mime in {"image/jpeg", "image/png", "image/gif", "image/webp"}:
        return mime
    return "image/png"


def extract_svg(text: str) -> str | None:
    """Pull the <svg>...</svg> element out of Claude's text response."""
    match = re.search(r"<svg[\s\S]*?</svg>", text, re.IGNORECASE)
    return match.group(0) if match else None


# ==============================================================================
# STEP 4: Use Case 1 - Text to Text (Native Claude Chatbot)
# ==============================================================================
def render_text_to_text(client: anthropic.Anthropic, model_name: str, max_tokens: int):
    st.header("1. Text -> Text Chatbot (Claude)")
    st.caption("Have a multi-turn conversation with Claude. History is stored in session_state.")

    # Initialize chat history
    if "claude_chat_messages" not in st.session_state:
        st.session_state.claude_chat_messages = []

    if st.button("Clear Chat History"):
        st.session_state.claude_chat_messages = []
        st.rerun()

    # Step 4a: Display previous messages
    for msg in st.session_state.claude_chat_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Step 4b: Read the user's next message
    user_prompt = st.chat_input("Type your message for Claude...")

    if user_prompt:
        st.session_state.claude_chat_messages.append({"role": "user", "content": user_prompt})
        with st.chat_message("user"):
            st.markdown(user_prompt)

        # Step 4c: Send the full message history to Claude
        # Note: Claude uses "user" and "assistant" roles directly, and requires max_tokens!
        with st.chat_message("assistant"):
            with st.spinner("Claude is thinking..."):
                try:
                    response = client.messages.create(
                        model=model_name,
                        max_tokens=max_tokens,
                        system="You are a helpful, friendly AI assistant.",
                        messages=st.session_state.claude_chat_messages,
                    )
                    reply_text = extract_text(response) or "Claude returned an empty response."
                    st.markdown(reply_text)
                    st.session_state.claude_chat_messages.append(
                        {"role": "assistant", "content": reply_text}
                    )
                except Exception as exc:
                    st.error(f"Error calling Claude: {exc}")


# ==============================================================================
# STEP 5: Use Case 2 - Text to Image (SVG Vector Graphics via Claude)
# ==============================================================================
def render_text_to_image(client: anthropic.Anthropic, model_name: str, max_tokens: int):
    st.header("2. Text -> Image Generator (SVG via Claude)")
    st.info(
        "Note for beginners: Claude does not have a native raster image generator "
        "(like PNG/JPEG diffusion models), but it excels at drawing **SVG vector graphics** "
        "directly from your prompt!"
    )

    prompt = st.text_area(
        "Describe the illustration or diagram you want Claude to draw:",
        placeholder="Example: A flat-design mountain landscape at sunset with a glowing orange sun and pine trees",
        height=100,
    )

    if st.button("Generate SVG Image", type="primary"):
        if not prompt.strip():
            st.warning("Please enter an image description first.")
            return

        with st.spinner("Claude is drawing your SVG illustration..."):
            try:
                response = client.messages.create(
                    model=model_name,
                    max_tokens=max(max_tokens, 2048),
                    system=(
                        "You are an expert SVG illustrator. Return ONLY valid, self-contained "
                        "SVG code starting with <svg viewBox=\"0 0 600 400\" xmlns=\"http://www.w3.org/2000/svg\"> "
                        "and ending with </svg>. Do not include explanations or markdown fences."
                    ),
                    messages=[{"role": "user", "content": f"Create a clean, colorful SVG for: {prompt}"}],
                )
                raw_text = extract_text(response)
                svg_code = extract_svg(raw_text)

                if svg_code:
                    # Render the SVG inside a centered HTML box
                    html_wrapper = (
                        "<div style='display:flex;justify-content:center;align-items:center;"
                        "background:#ffffff;border-radius:12px;padding:16px;border:1px solid #e5e7eb;'>"
                        f"{svg_code}</div>"
                    )
                    components.html(html_wrapper, height=440, scrolling=True)

                    st.download_button(
                        label="Download Image (SVG)",
                        data=svg_code.encode("utf-8"),
                        file_name="claude_illustration.svg",
                        mime="image/svg+xml",
                    )
                    with st.expander("View Generated SVG Code"):
                        st.code(svg_code, language="xml")
                else:
                    st.warning("Claude did not return valid SVG code. Try a simpler description.")
                    st.markdown(raw_text)
            except Exception as exc:
                st.error(f"Error generating SVG with Claude: {exc}")


# ==============================================================================
# STEP 6: Use Case 3 - Image to Text (Native Claude Vision)
# ==============================================================================
def render_image_to_text(client: anthropic.Anthropic, model_name: str, max_tokens: int):
    st.header("3. Image -> Text (Claude Vision)")
    st.caption("Upload an image and ask Claude to describe it, read text from it, or answer questions.")

    uploaded_image = st.file_uploader(
        "Upload an image", type=["png", "jpg", "jpeg", "webp", "gif"]
    )

    if uploaded_image is not None:
        st.image(uploaded_image, caption="Uploaded Image", width="stretch")

        question = st.text_input(
            "What would you like to ask Claude about this image?",
            value="Describe this image in detail.",
        )

        if st.button("Analyze Image", type="primary"):
            with st.spinner("Claude is analyzing your image..."):
                try:
                    # Claude expects images as a base64-encoded string inside a content block
                    image_bytes = uploaded_image.getvalue()
                    base64_image = base64.b64encode(image_bytes).decode("utf-8")
                    media_type = normalize_image_media_type(uploaded_image.type)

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
                                    {
                                        "type": "text",
                                        "text": question,
                                    },
                                ],
                            }
                        ],
                    )

                    st.subheader("Claude's Answer")
                    st.markdown(extract_text(response) or "No text response returned.")
                except Exception as exc:
                    st.error(f"Error analyzing image: {exc}")


# ==============================================================================
# STEP 7: Use Case 4 - Speech to Text (Transcribe Audio -> Ask Claude)
# ==============================================================================
def render_speech_to_text(client: anthropic.Anthropic, model_name: str, max_tokens: int):
    st.header("4. Speech -> Text (Transcription + Claude)")
    st.info(
        "Note for beginners: Claude's API does not accept raw audio files directly. "
        "Instead, we transcribe your `.wav` speech using `SpeechRecognition` and then "
        "send the transcript + your query to Claude!"
    )

    # Check if optional SpeechRecognition helper is installed
    try:
        import speech_recognition as sr
    except ImportError:
        st.warning(
            "Missing helper library `SpeechRecognition`. Install it with:\n\n"
            "`pip install -r requirements.txt`"
        )
        return

    input_method = st.radio(
        "Choose audio source:",
        ["Record with Microphone", "Upload WAV Audio File"],
        horizontal=True,
    )

    audio_bytes = None
    if input_method == "Record with Microphone":
        recorded_audio = st.audio_input("Click the microphone to record your voice")
        if recorded_audio is not None:
            audio_bytes = recorded_audio.getvalue()
    else:
        uploaded_audio = st.file_uploader("Upload a WAV audio file", type=["wav"])
        if uploaded_audio is not None:
            audio_bytes = uploaded_audio.getvalue()

    if audio_bytes is not None:
        st.audio(audio_bytes, format="audio/wav")

        task = st.selectbox(
            "What should Claude do with the transcribed speech?",
            [
                "Show the exact transcript only.",
                "Summarize the key points from this speech.",
                "Answer the spoken question.",
                "Ask a custom query about the audio",
            ],
        )

        custom_query = ""
        if task == "Ask a custom query about the audio":
            custom_query = st.text_input(
                "Enter your query about this audio:",
                placeholder="Example: Translate this speech to Hindi, or list action items.",
            ).strip()

        if st.button("Process Speech", type="primary"):
            if task == "Ask a custom query about the audio" and not custom_query:
                st.warning("Please enter your query first.")
                return

            with st.spinner("Step 1/2: Transcribing speech to text..."):
                try:
                    recognizer = sr.Recognizer()
                    with sr.AudioFile(io.BytesIO(audio_bytes)) as source:
                        audio_data = recognizer.record(source)
                    transcript = recognizer.recognize_google(audio_data)
                except sr.UnknownValueError:
                    st.warning("Could not understand the audio. Please speak clearly and try again.")
                    return
                except Exception as exc:
                    st.error(f"Speech transcription error: {exc}")
                    return

            st.subheader("Transcribed Speech")
            st.write(transcript)

            if task == "Show the exact transcript only.":
                return

            # Step 7b: Send the transcript and user's instruction/query to Claude
            instruction = custom_query if task == "Ask a custom query about the audio" else task
            with st.spinner("Step 2/2: Asking Claude..."):
                try:
                    response = client.messages.create(
                        model=model_name,
                        max_tokens=max_tokens,
                        messages=[
                            {
                                "role": "user",
                                "content": (
                                    f"Instruction: {instruction}\n\n"
                                    f"Transcribed speech:\n{transcript}"
                                ),
                            }
                        ],
                    )
                    st.subheader("Claude's Response")
                    st.markdown(extract_text(response) or "No response returned.")
                except Exception as exc:
                    st.error(f"Error calling Claude: {exc}")


# ==============================================================================
# STEP 8: Use Case 5 - Text to Speech (Claude + gTTS)
# ==============================================================================
def render_text_to_speech(client: anthropic.Anthropic, model_name: str, max_tokens: int):
    st.header("5. Text -> Speech (Claude + gTTS)")
    st.info(
        "Note for beginners: Claude does not have a built-in Text-to-Speech API. "
        "Here we optionally let **Claude** answer your prompt, then use `gTTS` "
        "(Google Text-to-Speech) to convert the text into playable MP3 audio."
    )

    # Check if optional gTTS helper is installed
    try:
        from gtts import gTTS
    except ImportError:
        st.warning(
            "Missing helper library `gTTS`. Install it with:\n\n"
            "`pip install -r requirements.txt`"
        )
        return

    text_input = st.text_area(
        "Enter text to speak (or a question for Claude):",
        value="Hello! Welcome to your beginner multimodal AI chatbot powered by Anthropic Claude and Streamlit.",
        height=120,
    )

    ask_claude_first = st.checkbox(
        "Chatbot mode: Ask Claude to answer my text first, then read Claude's answer aloud"
    )

    language = st.selectbox(
        "Speech Language",
        options=["en", "hi", "es", "fr", "de"],
        format_func=lambda code: {
            "en": "English (en)",
            "hi": "Hindi (hi)",
            "es": "Spanish (es)",
            "fr": "French (fr)",
            "de": "German (de)",
        }[code],
    )

    if st.button("Generate Speech", type="primary"):
        if not text_input.strip():
            st.warning("Please enter some text first.")
            return

        with st.spinner("Generating speech..."):
            try:
                text_to_speak = text_input.strip()

                # Step 8a (optional): Ask Claude to generate a spoken reply first
                if ask_claude_first:
                    response = client.messages.create(
                        model=model_name,
                        max_tokens=max_tokens,
                        system="Give a clear, concise, friendly answer in 2-3 sentences suitable for reading aloud.",
                        messages=[{"role": "user", "content": text_to_speak}],
                    )
                    text_to_speak = extract_text(response) or text_to_speak
                    st.subheader("Claude's Text Reply")
                    st.markdown(text_to_speak)

                # Step 8b: Convert the text into MP3 audio in memory using gTTS
                mp3_buffer = io.BytesIO()
                tts = gTTS(text=text_to_speak, lang=language)
                tts.write_to_fp(mp3_buffer)
                mp3_bytes = mp3_buffer.getvalue()

                st.subheader("Generated Speech")
                st.audio(mp3_bytes, format="audio/mp3")
                st.download_button(
                    label="Download Audio (MP3)",
                    data=mp3_bytes,
                    file_name="claude_speech.mp3",
                    mime="audio/mpeg",
                )
            except Exception as exc:
                st.error(f"Error generating speech: {exc}")


# ==============================================================================
# STEP 9: Main App Layout & Sidebar Navigation
# ==============================================================================
def main():
    st.set_page_config(
        page_title="Claude Multimodal Chatbot",
        page_icon="🧠",
        layout="wide",
    )

    st.title("🧠 Beginner Claude Multimodal Chatbot")

    # Initialize the Anthropic Claude client from .env
    client = get_claude_client()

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

    # Show active Claude model settings in the sidebar
    st.sidebar.divider()
    st.sidebar.subheader("Claude Model Settings")
    claude_model = st.sidebar.text_input("Anthropic Model", value=DEFAULT_CLAUDE_MODEL)
    max_tokens = st.sidebar.slider("Max Output Tokens", min_value=256, max_value=4096, value=DEFAULT_MAX_TOKENS, step=128)

    # Route to the selected use case
    if selected_mode == "1. Text -> Text":
        render_text_to_text(client, claude_model, max_tokens)
    elif selected_mode == "2. Text -> Image":
        render_text_to_image(client, claude_model, max_tokens)
    elif selected_mode == "3. Image -> Text":
        render_image_to_text(client, claude_model, max_tokens)
    elif selected_mode == "4. Speech -> Text":
        render_speech_to_text(client, claude_model, max_tokens)
    elif selected_mode == "5. Text -> Speech":
        render_text_to_speech(client, claude_model, max_tokens)


if __name__ == "__main__":
    main()
