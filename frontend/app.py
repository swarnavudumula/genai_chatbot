"""
Frontend: Beginner Multimodal AI Chatbot UI (Streamlit -> FastAPI)
==================================================================
Notice what is NOT in this file:
  - NO API keys!
  - NO google-genai or anthropic imports!

This Streamlit frontend only talks to our FastAPI backend over HTTP using the
`requests` library. The backend holds the .env secrets and calls Gemini/Claude.

How to run (from inside genai_chatbot/):
  Terminal 1 (Backend):   uvicorn backend.main:app --reload
  Terminal 2 (Frontend):  streamlit run frontend/app.py
"""

# ==============================================================================
# STEP 1: Import frontend-only Python libraries
# ==============================================================================
import base64
import io
import os

import requests
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image


# ==============================================================================
# STEP 2: Backend URL & HTTP Helper Functions
# ==============================================================================
DEFAULT_BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")


def check_backend_health(backend_url: str) -> dict | None:
    """Call GET /health to verify the FastAPI backend is reachable."""
    try:
        resp = requests.get(f"{backend_url}/health", timeout=5)
        if resp.ok:
            return resp.json()
    except requests.RequestException:
        return None
    return None


def _basic_auth(require_auth: bool = True) -> tuple[str, str] | None:
    """Return (username, password) for HTTP Basic Auth when logged in."""
    if not require_auth:
        return None
    return st.session_state.get("auth_credentials")


def _clear_auth_session():
    """Remove login credentials, user profile, and chat history from session_state."""
    for key in ("auth_credentials", "current_user", "chat_messages"):
        st.session_state.pop(key, None)


def post_json(
    backend_url: str,
    endpoint: str,
    payload: dict,
    timeout: int = 120,
    require_auth: bool = True,
) -> dict | None:
    """Send a JSON POST request to FastAPI and return the parsed JSON response."""
    url = f"{backend_url}{endpoint}"
    try:
        resp = requests.post(
            url,
            json=payload,
            auth=_basic_auth(require_auth),
            timeout=timeout,
        )
    except requests.ConnectionError:
        st.error(
            f"Cannot connect to FastAPI backend at `{backend_url}`.\n\n"
            "Start it in another terminal from `genai_chatbot/`:\n\n"
            "`uvicorn backend.main:app --reload`"
        )
        return None
    except requests.RequestException as exc:
        st.error(f"Network error calling backend: {exc}")
        return None

    if resp.status_code == 401 and require_auth:
        _clear_auth_session()
        st.warning("Authentication failed or expired. Please log in again.")
        st.rerun()

    if not resp.ok:
        detail = _extract_error_detail(resp)
        st.error(f"Backend returned HTTP {resp.status_code}: {detail}")
        return None
    return resp.json()


def post_multipart(
    backend_url: str,
    endpoint: str,
    files: dict,
    data: dict,
    timeout: int = 120,
    require_auth: bool = True,
) -> dict | None:
    """Send a file upload (multipart/form-data) POST request to FastAPI."""
    url = f"{backend_url}{endpoint}"
    try:
        resp = requests.post(
            url,
            files=files,
            data=data,
            auth=_basic_auth(require_auth),
            timeout=timeout,
        )
    except requests.ConnectionError:
        st.error(
            f"Cannot connect to FastAPI backend at `{backend_url}`.\n\n"
            "Start it in another terminal from `genai_chatbot/`:\n\n"
            "`uvicorn backend.main:app --reload`"
        )
        return None
    except requests.RequestException as exc:
        st.error(f"Network error calling backend: {exc}")
        return None

    if resp.status_code == 401 and require_auth:
        _clear_auth_session()
        st.warning("Authentication failed or expired. Please log in again.")
        st.rerun()

    if not resp.ok:
        detail = _extract_error_detail(resp)
        st.error(f"Backend returned HTTP {resp.status_code}: {detail}")
        return None
    return resp.json()


def _extract_error_detail(resp: requests.Response) -> str:
    """Read FastAPI's JSON `detail` field cleanly if available."""
    try:
        body = resp.json()
        return str(body.get("detail", body))
    except ValueError:
        return resp.text


# ==============================================================================
# STEP 3: Use Case 1 - Text -> Text (POST /api/text-to-text)
# ==============================================================================
def render_text_to_text(backend_url: str, provider: str, model_name: str, max_tokens: int):
    st.header(f"1. Text -> Text Chatbot ({provider.title()})")
    st.caption("Sends your chat history to `POST /api/text-to-text` on the FastAPI backend.")

    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = []

    if st.button("Clear Chat History"):
        st.session_state.chat_messages = []
        st.rerun()

    # Display previous messages
    for msg in st.session_state.chat_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    user_prompt = st.chat_input(f"Ask {provider.title()} anything...")
    if user_prompt:
        st.session_state.chat_messages.append({"role": "user", "content": user_prompt})
        with st.chat_message("user"):
            st.markdown(user_prompt)

        with st.chat_message("assistant"):
            with st.spinner(f"Calling FastAPI -> {provider.title()}..."):
                result = post_json(
                    backend_url,
                    "/api/text-to-text",
                    {
                        "provider": provider,
                        "model": model_name,
                        "messages": st.session_state.chat_messages,
                        "max_tokens": max_tokens,
                    },
                )
                if result:
                    reply = result["reply"]
                    st.markdown(reply)
                    st.session_state.chat_messages.append(
                        {"role": "assistant", "content": reply}
                    )


# ==============================================================================
# STEP 4: Use Case 2 - Text -> Image (POST /api/text-to-image)
# ==============================================================================
def render_text_to_image(backend_url: str, provider: str, model_name: str, max_tokens: int):
    st.header(f"2. Text -> Image Generator ({provider.title()})")
    if provider == "gemini":
        st.caption("Calls `POST /api/text-to-image` to generate a PNG image using Gemini.")
    else:
        st.info(
            "Claude does not have a native raster image generator, so the backend asks "
            "Claude to draw an **SVG vector graphic** from your prompt."
        )

    prompt = st.text_area(
        "Describe the image you want to generate:",
        placeholder="Example: A cozy study desk with a glowing laptop, coffee mug, and rainy window at night",
        height=100,
    )

    aspect_ratio = "1:1"
    if provider == "gemini":
        aspect_ratio = st.selectbox("Aspect Ratio", ["1:1", "16:9", "9:16", "4:3", "3:4"])

    if st.button("Generate Image", type="primary"):
        if not prompt.strip():
            st.warning("Please enter an image description first.")
            return

        with st.spinner(f"Calling FastAPI -> {provider.title()}..."):
            result = post_json(
                backend_url,
                "/api/text-to-image",
                {
                    "provider": provider,
                    "model": model_name,
                    "prompt": prompt.strip(),
                    "aspect_ratio": aspect_ratio,
                    "max_tokens": max_tokens,
                },
            )

        if result:
            image_bytes = base64.b64decode(result["image_base64"])
            if result["media_type"] == "image/svg+xml" and result.get("svg_code"):
                svg_code = result["svg_code"]
                html_wrapper = (
                    "<div style='display:flex;justify-content:center;align-items:center;"
                    "background:#ffffff;border-radius:12px;padding:16px;border:1px solid #e5e7eb;'>"
                    f"{svg_code}</div>"
                )
                components.html(html_wrapper, height=440, scrolling=True)
                st.download_button(
                    label="Download Image (SVG)",
                    data=image_bytes,
                    file_name="generated_image.svg",
                    mime="image/svg+xml",
                )
                with st.expander("View Generated SVG Code"):
                    st.code(svg_code, language="xml")
            else:
                image = Image.open(io.BytesIO(image_bytes))
                st.image(image, caption=prompt, width="stretch")
                st.download_button(
                    label="Download Image (PNG)",
                    data=image_bytes,
                    file_name="generated_image.png",
                    mime="image/png",
                )


# ==============================================================================
# STEP 5: Use Case 3 - Image -> Text (POST /api/image-to-text)
# ==============================================================================
def render_image_to_text(backend_url: str, provider: str, model_name: str, max_tokens: int):
    st.header(f"3. Image -> Text Vision ({provider.title()})")
    st.caption("Uploads your image + question to `POST /api/image-to-text` via multipart/form-data.")

    allowed_types = ["png", "jpg", "jpeg", "webp"] + (["gif"] if provider == "claude" else [])
    uploaded_image = st.file_uploader("Upload an image", type=allowed_types)

    if uploaded_image is not None:
        st.image(uploaded_image, caption="Uploaded Image", width="stretch")
        question = st.text_input(
            "What would you like to ask about this image?",
            value="Describe this image in detail.",
        )

        if st.button("Analyze Image", type="primary"):
            with st.spinner(f"Calling FastAPI -> {provider.title()} Vision..."):
                result = post_multipart(
                    backend_url,
                    "/api/image-to-text",
                    files={
                        "file": (
                            uploaded_image.name,
                            uploaded_image.getvalue(),
                            uploaded_image.type or "image/png",
                        )
                    },
                    data={
                        "question": question,
                        "provider": provider,
                        "model": model_name,
                        "max_tokens": str(max_tokens),
                    },
                )
            if result:
                st.subheader(f"{provider.title()}'s Answer")
                st.markdown(result["answer"])


# ==============================================================================
# STEP 6: Use Case 4 - Speech -> Text (POST /api/speech-to-text)
# ==============================================================================
def render_speech_to_text(backend_url: str, provider: str, model_name: str, max_tokens: int):
    st.header(f"4. Speech -> Text ({provider.title()})")
    if provider == "gemini":
        st.caption("Uploads recorded/file audio + your query to `POST /api/speech-to-text` (native Gemini audio).")
    else:
        st.info(
            "For Claude, the backend transcribes your `.wav` audio with `SpeechRecognition` "
            "and then sends the transcript + your query to Claude."
        )

    input_method = st.radio(
        "Choose audio source:",
        ["Record with Microphone", "Upload Audio File"],
        horizontal=True,
    )

    audio_bytes = None
    filename = "recording.wav"
    mime_type = "audio/wav"

    if input_method == "Record with Microphone":
        recorded_audio = st.audio_input("Click the microphone to record your voice")
        if recorded_audio is not None:
            audio_bytes = recorded_audio.getvalue()
            filename = "recording.wav"
            mime_type = "audio/wav"
    else:
        file_types = ["wav"] if provider == "claude" else ["wav", "mp3", "m4a", "ogg", "flac"]
        uploaded_audio = st.file_uploader("Upload an audio file", type=file_types)
        if uploaded_audio is not None:
            audio_bytes = uploaded_audio.getvalue()
            filename = uploaded_audio.name
            mime_type = uploaded_audio.type or "audio/wav"

    if audio_bytes is not None:
        st.audio(audio_bytes, format=mime_type)

        task = st.selectbox(
            f"What should {provider.title()} do with this speech?",
            [
                "Transcribe the audio word-for-word.",
                "Transcribe the audio and summarize the key points.",
                "Listen to the spoken question and answer it.",
                "Ask a custom query about the audio",
            ],
        )

        prompt_to_send = task
        if task == "Ask a custom query about the audio":
            custom_query = st.text_input(
                "Enter your query about this audio:",
                placeholder="Example: Translate this speech to Hindi, or extract action items.",
            )
            prompt_to_send = custom_query.strip()

        if st.button("Submit", type="primary"):
            if not prompt_to_send:
                st.warning("Please enter your query first.")
                return

            transcript_only = (
                provider == "claude" and task == "Transcribe the audio word-for-word."
            )

            with st.spinner(f"Calling FastAPI -> {provider.title()}..."):
                result = post_multipart(
                    backend_url,
                    "/api/speech-to-text",
                    files={"file": (filename, audio_bytes, mime_type)},
                    data={
                        "prompt": prompt_to_send,
                        "transcript_only": str(transcript_only).lower(),
                        "provider": provider,
                        "model": model_name,
                        "max_tokens": str(max_tokens),
                    },
                )

            if result:
                if result.get("transcript"):
                    st.subheader("Transcribed Speech")
                    st.write(result["transcript"])
                if not transcript_only:
                    st.subheader("Result")
                    st.markdown(result["answer"])


# ==============================================================================
# STEP 7: Use Case 5 - Text -> Speech (POST /api/text-to-speech)
# ==============================================================================
def render_text_to_speech(
    backend_url: str,
    provider: str,
    tts_model: str,
    text_model: str,
    max_tokens: int,
):
    st.header(f"5. Text -> Speech ({provider.title()})")
    if provider == "gemini":
        st.caption("Calls `POST /api/text-to-speech` using Gemini's native TTS voices.")
    else:
        st.info("For Claude, the backend optionally asks Claude first, then uses `gTTS` to create MP3 speech.")

    text_input = st.text_area(
        "Enter text to speak:",
        value="Hello! Welcome to our FastAPI and Streamlit multimodal AI chatbot.",
        height=120,
    )

    ask_llm_first = st.checkbox(
        f"Chatbot mode: Ask {provider.title()} to answer my text first, then read the answer aloud"
    )

    voice_name = "Kore"
    language = "en"
    if provider == "gemini":
        voice_name = st.selectbox(
            "Choose a Gemini Voice",
            ["Kore", "Puck", "Charon", "Fenrir", "Zephyr", "Veda"],
        )
    else:
        language = st.selectbox(
            "Speech Language (gTTS)",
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

        with st.spinner(f"Calling FastAPI -> {provider.title()} TTS..."):
            result = post_json(
                backend_url,
                "/api/text-to-speech",
                {
                    "provider": provider,
                    "text": text_input.strip(),
                    "tts_model": tts_model,
                    "text_model": text_model,
                    "voice_name": voice_name,
                    "language": language,
                    "ask_llm_first": ask_llm_first,
                    "max_tokens": max_tokens,
                },
            )

        if result:
            if ask_llm_first:
                st.subheader(f"{provider.title()}'s Text Reply")
                st.markdown(result["text_spoken"])

            audio_bytes = base64.b64decode(result["audio_base64"])
            media_type = result["media_type"]
            file_ext = "wav" if media_type == "audio/wav" else "mp3"

            st.subheader("Generated Speech")
            st.audio(audio_bytes, format=media_type)
            st.download_button(
                label=f"Download Audio ({file_ext.upper()})",
                data=audio_bytes,
                file_name=f"{provider}_speech.{file_ext}",
                mime=media_type,
            )


# ==============================================================================
# STEP 8: Login & Registration Gate (shown until user logs in successfully)
# ==============================================================================
def render_auth_screen(backend_url: str, backend_online: bool):
    """Display Sign In and Create Account forms before granting chatbot access."""
    _, center_col, _ = st.columns([1, 2, 1])
    with center_col:
        st.subheader("Sign in to access the Multimodal Chatbot")
        if not backend_online:
            st.error(
                f"Backend is offline at `{backend_url}`. Start FastAPI first:\n\n"
                "`uvicorn backend.main:app --reload`"
            )

        login_tab, register_tab = st.tabs(["Sign In", "Create Account"])

        with login_tab:
            with st.form("login_form"):
                identifier = st.text_input("Username or Email")
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Sign In", type="primary", width="stretch")

            if submitted:
                if not identifier.strip() or not password:
                    st.warning("Please enter both your username/email and password.")
                else:
                    result = post_json(
                        backend_url,
                        "/api/auth/login",
                        {"identifier": identifier.strip(), "password": password},
                        require_auth=False,
                    )
                    if result:
                        st.session_state.auth_credentials = (identifier.strip(), password)
                        st.session_state.current_user = result["user"]
                        st.success(f"Welcome back, {result['user']['full_name']}!")
                        st.rerun()

        with register_tab:
            with st.form("register_form"):
                full_name = st.text_input("Full Name", placeholder="e.g. Priya Sharma")
                username = st.text_input("Username", placeholder="letters, numbers, _ . -")
                email = st.text_input("Email", placeholder="priya@example.com")
                password = st.text_input("Password (min 6 characters)", type="password")
                confirm_password = st.text_input("Confirm Password", type="password")
                reg_submitted = st.form_submit_button(
                    "Create Account", type="primary", width="stretch"
                )

            if reg_submitted:
                if not all([full_name.strip(), username.strip(), email.strip(), password]):
                    st.warning("Please fill in all fields.")
                elif len(password) < 6:
                    st.warning("Password must be at least 6 characters long.")
                elif password != confirm_password:
                    st.warning("Passwords do not match.")
                else:
                    created = post_json(
                        backend_url,
                        "/api/auth/register",
                        {
                            "full_name": full_name.strip(),
                            "username": username.strip(),
                            "email": email.strip(),
                            "password": password,
                        },
                        require_auth=False,
                    )
                    if created:
                        st.success(
                            f"Account created for **{created['full_name']}** (`@{created['username']}`)! "
                            "Switch to the **Sign In** tab to log in."
                        )


# ==============================================================================
# STEP 9: Main App Layout & Sidebar Navigation
# ==============================================================================
def main():
    st.set_page_config(
        page_title="Multimodal AI Chatbot (FastAPI + Streamlit)",
        page_icon="🤖",
        layout="wide",
    )

    st.title("🤖 Beginner Multimodal AI Chatbot")
    st.caption("Frontend: Streamlit  |  Backend: FastAPI REST API + SQLite Auth")

    # Sidebar: Backend Connection Status
    st.sidebar.title("Backend & Account")
    backend_url = st.sidebar.text_input("FastAPI Backend URL", value=DEFAULT_BACKEND_URL).rstrip("/")

    health = check_backend_health(backend_url)
    if health:
        st.sidebar.success("Backend Connected (/health OK)")
        defaults = health.get("defaults", {})
        providers_status = health.get("providers", {})
    else:
        st.sidebar.error("Backend Offline — start `uvicorn backend.main:app --reload`")
        defaults = {}
        providers_status = {}

    # ACCESS GATE: Block chatbot access until the user logs in successfully
    if not st.session_state.get("auth_credentials"):
        st.sidebar.info("Please sign in to unlock the chatbot.")
        render_auth_screen(backend_url, backend_online=bool(health))
        return

    # Logged-in user card + Logout button in sidebar
    user = st.session_state.get("current_user", {})
    st.sidebar.markdown(
        f"**Signed in as:** {user.get('full_name', 'User')} (`@{user.get('username', '')}`)"
    )
    if st.sidebar.button("Log Out", width="stretch"):
        _clear_auth_session()
        st.rerun()

    st.sidebar.divider()
    st.sidebar.subheader("LLM Provider")

    # Sidebar: Provider Dropdown (Gemini or Claude)
    provider = st.sidebar.selectbox(
        "Choose LLM Provider",
        options=["gemini", "claude"],
        format_func=lambda p: "Google Gemini" if p == "gemini" else "Anthropic Claude",
    )

    # Helpful indicator showing if the selected provider's API key is configured in .env
    if health and not providers_status.get(provider, False):
        key_name = "GOOGLE_API_KEY" if provider == "gemini" else "ANTHROPIC_API_KEY"
        st.sidebar.warning(f"`{key_name}` is not configured in `genai_chatbot/.env`.")

    # Sidebar: Use Case Navigation
    st.sidebar.divider()
    st.sidebar.subheader("Navigation")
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

    # Sidebar: Model Settings (pre-filled from FastAPI /health defaults)
    st.sidebar.divider()
    st.sidebar.subheader("Model Settings")
    max_tokens = int(defaults.get("max_tokens", 1024))

    if provider == "gemini":
        text_model = st.sidebar.text_input(
            "Text / Vision / Audio Model",
            value=defaults.get("gemini_text_model", "gemini-3.7-flash"),
        )
        image_model = st.sidebar.text_input(
            "Image Generation Model",
            value=defaults.get("gemini_image_model", "gemini-3.1-flash-image"),
        )
        tts_model = st.sidebar.text_input(
            "Text-to-Speech Model",
            value=defaults.get("gemini_tts_model", "gemini-3.8-flash-tts"),
        )
    else:
        text_model = st.sidebar.text_input(
            "Claude Model",
            value=defaults.get("claude_model", "claude-sonnet-5-5"),
        )
        image_model = text_model
        tts_model = text_model
        max_tokens = st.sidebar.slider(
            "Max Output Tokens", min_value=256, max_value=4096, value=max_tokens, step=128
        )

    # Route to the selected use case
    if selected_mode == "1. Text -> Text":
        render_text_to_text(backend_url, provider, text_model, max_tokens)
    elif selected_mode == "2. Text -> Image":
        render_text_to_image(backend_url, provider, image_model, max_tokens)
    elif selected_mode == "3. Image -> Text":
        render_image_to_text(backend_url, provider, text_model, max_tokens)
    elif selected_mode == "4. Speech -> Text":
        render_speech_to_text(backend_url, provider, text_model, max_tokens)
    elif selected_mode == "5. Text -> Speech":
        render_text_to_speech(backend_url, provider, tts_model, text_model, max_tokens)


if __name__ == "__main__":
    main()
