# Beginner Multimodal AI Chatbot (FastAPI + SQLite Auth + Streamlit)

A beginner-friendly client–server multimodal AI chatbot with **SQLite User Authentication & HTTP Basic Auth** (simple **Username + Password** in Swagger `/docs` and Streamlit), supporting **Google Gemini** and **Anthropic Claude** across all 5 use cases:

1. **Text → Text** — Multi-turn chatbot with conversation memory
2. **Text → Image** — Generate PNG images (Gemini) or SVG vector graphics (Claude)
3. **Image → Text** — Upload an image and ask questions about it
4. **Speech → Text** — Record voice or upload audio to transcribe or run a custom query
5. **Text → Speech** — Turn text (or a chatbot reply) into playable WAV/MP3 audio

---

## Folder Structure

```text
genai_chatbot/
├── data/
│   └── users.db                   # Auto-created SQLite database storing registered users
├── backend/
│   ├── main.py                    # FastAPI app: /health, /api/auth/*, and 5 protected /api/* routes
│   ├── config.py                  # Loads .env secrets and SQLite DB path
│   ├── database.py                # Built-in sqlite3 helper creating & querying the `users` table
│   ├── schemas.py                 # Pydantic models for Auth and all 5 chatbot endpoints
│   └── services/
│       ├── auth_service.py        # PBKDF2 password hashing + HTTPBasic Depends(get_current_user)
│       ├── gemini_service.py      # Google Gemini logic for all 5 use cases
│       └── claude_service.py      # Anthropic Claude logic for all 5 use cases
├── frontend/
│   └── app.py                     # Streamlit UI with Login/Register gate (sends HTTP Basic Auth)
├── docs/                          # Visual API process flow & sequence diagram PDFs
├── standalone/                    # Archived original single-file Streamlit apps
├── .env                           # API keys + SQLite settings (read ONLY by backend)
├── .env.example                   # Template environment file
├── requirements.txt               # Single requirements file for your venv
└── README.md                      # This guide
```

---

## Quick Start (Step-by-Step)

### 1. Start the FastAPI Backend (Terminal 1)

```powershell
cd genai_chatbot
.\venv\Scripts\Activate.ps1
uvicorn backend.main:app --reload
```

- On startup, FastAPI automatically creates `genai_chatbot/data/users.db` and the `users` table.
- Open Swagger UI at `http://127.0.0.1:8000/docs` — register a user via `POST /api/auth/register`, then click **Authorize 🔒** and enter your **Username** and **Password** directly (standard HTTP Basic auth, no Bearer token needed!).

### 2. Start the Streamlit Frontend (Terminal 2)

```powershell
cd genai_chatbot
.\venv\Scripts\Activate.ps1
streamlit run frontend/app.py
```

1. Open `http://localhost:8501` — the chatbot is locked behind the **Sign In / Create Account** screen.
2. Switch to **Create Account** to register a new user (stored in `data/users.db` with a salted PBKDF2 hash).
3. Switch to **Sign In** and log in — the full chatbot unlocks and every API call automatically sends your HTTP Basic credentials.
4. Click **Log Out** in the sidebar anytime to clear your session and lock the app again.

---

## FastAPI Endpoints Reference

| Method | Endpoint | Auth Required | Description |
|---|---|---|---|
| `GET` | `/health` | Public | Server status, available providers, and default models |
| `POST` | `/api/auth/register` | Public | Register a new user in SQLite |
| `POST` | `/api/auth/login` | Public | Verify credentials against SQLite and return user profile |
| `GET` | `/api/auth/me` | 🔒 Username + Password | Verify HTTP Basic credentials and return logged-in user profile |
| `POST` | `/api/text-to-text` | 🔒 Username + Password | Multi-turn chatbot (`gemini` / `claude`) |
| `POST` | `/api/text-to-image` | 🔒 Username + Password | Generates PNG (Gemini) or SVG (Claude) |
| `POST` | `/api/image-to-text` | 🔒 Username + Password | Analyzes an uploaded image + question |
| `POST` | `/api/speech-to-text` | 🔒 Username + Password | Transcribes audio or answers a custom query |
| `POST` | `/api/text-to-speech` | 🔒 Username + Password | Converts text (or LLM answer) into WAV/MP3 audio |
