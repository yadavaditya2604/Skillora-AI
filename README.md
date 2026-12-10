# Skillora – AI Interview Agent

**Skillora** is a Streamlit-based AI mock interview web application designed to help students and job seekers practice role-specific interviews. Candidates can register a profile with their PDF resume, practice with an untimed warm-up question, answer personalized timed questions via text or voice, receive per-question and overall AI coaching from Google Gemini, download a PDF performance report, and review past interview sessions.

---

## Main Features

- **Account Authentication:** Sign up and log in with `scrypt` password hashing and persistent 30-day session cookies backed by PostgreSQL (`DATABASE_URL`) or local SQLite.
- **Candidate Profile & Resume Parsing:** Upload a text-based PDF resume (`pypdf`) and select a target job role and experience level.
- **Personalized Interview Setup:** Generates 8 role- and resume-focused questions using Google Gemini (`gemini-3.5-flash-lite`).
- **Untimed Warm-up Question:** Practice typing, voice input, and Piper text-to-speech with a **Stop reading** control before starting timed questions.
- **Timed Forward-Only Interview:**
  - Question-based time allowance with an extra 15 seconds per question.
  - Timer starts only after Piper finishes reading or is stopped, pauses on exit, and resists Streamlit reruns.
  - Final 30-second `"Wrap up your answer"` warning.
- **Dual Voice Input:**
  - **Hold to speak:** Browser-based Web Speech API (`Chrome` / `Edge`).
  - **Start / Stop recording:** Local Windows microphone recording via `PyAudio` + `SpeechRecognition`.
- **AI Feedback, Coaching & PDF Reports:** Per-question scoring (`Score: X/10`), overall 7-section coaching summary, downloadable ReportLab PDF report, and per-user interview history.
- **Support Chat & Contact Form:** Floating Gemini-powered help assistant and database-backed contact form.

---

## Technologies Used

- **Frontend / Framework:** Python 3.13, Streamlit (`>= 1.57.0`)
- **AI:** Google Gemini (`google-genai`)
- **Database:** SQLAlchemy 2.0 + Alembic + psycopg 3 (local SQLite `interview_agent.db` by default; PostgreSQL-ready via `DATABASE_URL`)
- **Text-to-Speech:** Piper TTS (`piper-tts`, `onnxruntime`) + Windows `winsound`
- **Speech-to-Text:** Browser Web Speech API (`st.components.v2`) & `SpeechRecognition` + `PyAudio`
- **PDF Processing & Reports:** `pypdf`, `reportlab`

---

## Windows Setup Instructions (Recommended)

> **Python version note:** Use **Python 3.13** (for example the existing `voice_venv` environment). Newer versions such as Python 3.15 may not have prebuilt wheels for `piper-tts`, `onnxruntime`, or `PyAudio`.

### 1. Open the project in VS Code

```powershell
cd "c:\Users\Aditya yadav\OneDrive\Desktop\AI_Interview_Agent"
```

### 2. Create and activate a virtual environment (or use `voice_venv`)

If you already have `voice_venv`:

```powershell
.\voice_venv\Scripts\Activate.ps1
```

If setting up from scratch on Python 3.13:

```powershell
py -3.13 -m venv voice_venv
.\voice_venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

*(Note: `PyAudio` in `requirements.txt` uses `sys_platform == "win32"`, so it installs automatically on Windows and is skipped on Linux servers.)*

### 3. Configure your Gemini API key

1. Copy `.env.example` to `.env`:
   ```powershell
   Copy-Item .env.example .env
   ```
2. Open `.env` and add your API key from Google AI Studio:
   ```env
   GEMINI_API_KEY=your_actual_key_here
   ```
3. *(Optional)* Verify the Gemini connection:
   ```powershell
   python test_gemini.py
   ```

### 4. Database Configuration (SQLite & PostgreSQL)

Skillora AI uses **SQLAlchemy 2.0**, **Alembic**, and **psycopg 3** (`psycopg[binary]`) so the application works both locally and with PostgreSQL:

- **Local SQLite mode (default):** If `DATABASE_URL` is not set in `.env`, the app automatically connects to the local `interview_agent.db` SQLite database.
- **PostgreSQL mode:** Set `DATABASE_URL` inside your `.env` file (never in source code or Git-tracked files):
  ```env
  DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST/DBNAME?sslmode=require
  ```
  You can also set `DIRECT_DATABASE_URL` if your PostgreSQL host provides a separate unpooled connection string for schema migrations.
- **Alembic schema migrations:** Application startup does not modify a PostgreSQL schema automatically. When initializing or updating a PostgreSQL database, apply migrations with Alembic:
  ```powershell
  alembic upgrade head
  ```
  To preview the generated PostgreSQL SQL without connecting to a database:
  ```powershell
  alembic upgrade head --sql
  ```

> **Note:** Local development without `DATABASE_URL` continues using `interview_agent.db` cleanly. Keep a separate Neon branch for production—do not initialize or overwrite a production branch until you are ready to deploy.

#### Initializing a Separate Production Neon Branch

1. Create a separate `production` branch inside your Neon Free project and copy its **pooled** `DATABASE_URL` and **direct** `DIRECT_DATABASE_URL` (`postgresql+psycopg://...?sslmode=require`).
2. Keep credentials strictly in environment variables or your host's Secrets manager (never commit `.env` or `.streamlit/secrets.toml`).
3. Apply the Alembic schema to the new production branch once using its direct URL:
   ```powershell
   $env:DIRECT_DATABASE_URL="postgresql+psycopg://USER:PASSWORD@DIRECT_HOST/DBNAME?sslmode=require"
   alembic upgrade head
   alembic current
   ```
4. If migrating existing SQLite records to production, back up `interview_agent.db` first, transfer rows inside a transaction, reset PostgreSQL `IDENTITY` sequences (`candidates`, `interview_results`, `contact_messages`), and verify row counts before opening public traffic.

### 5. Piper TTS Voice Models (Local Windows)

Piper voice files (`*.onnx` and `*.onnx.json`) are excluded from Git because of their file size (~60–120 MB each). Ensure these files exist in the project root folder for Piper voice reading to work:

- `en_US-ryan-high.onnx` and `en_US-ryan-high.onnx.json` (Male voice)
- `en_US-amy-medium.onnx` and `en_US-amy-medium.onnx.json` (Female voice)

If any model file is missing, the app still runs and displays a clear warning instead of crashing.

### 6. Run the application

```powershell
streamlit run app.py
```

Open the local URL shown in the terminal (usually `http://localhost:8501`).

---

## Voice Input & Audio Notes

- **Piper TTS:** Uses Windows `winsound` to play synthesized `.wav` audio on your computer's speakers. On Linux/cloud servers, `winsound` is unavailable, so local speaker playback is disabled gracefully.
- **Hold to speak:** Runs inside the user's browser using the Web Speech API. Use **Google Chrome** or **Microsoft Edge** and allow microphone permissions. Browser speech capture requires `localhost` or `HTTPS`.
- **Start / Stop recording:** Uses `PyAudio` to record from the local machine's microphone and transcribes with Google Speech Recognition.

---

## Recommended Free Hosting & Cloud Limitations

Recommended zero-cost setup: **Streamlit Community Cloud** (app hosting) + **Neon Free** (managed PostgreSQL).

When configuring Streamlit Community Cloud:
- Select **Python 3.13** in Advanced Settings and set main file path to `app.py`.
- Add top-level secrets in **App settings -> Secrets**:
  ```toml
  GEMINI_API_KEY = "your_gemini_api_key"
  DATABASE_URL = "postgresql+psycopg://USER:PASSWORD@POOLER_HOST/DBNAME?sslmode=require"
  DIRECT_DATABASE_URL = "postgresql+psycopg://USER:PASSWORD@DIRECT_HOST/DBNAME?sslmode=require"
  ```

While the core web app (authentication, PDF resume upload, Gemini questions/evaluation, PDF reports, history, and browser **Hold to speak** over HTTPS) works on Linux hosting such as **Streamlit Community Cloud**, note these free-tier limitations:

1. **Server-side Piper audio (`winsound`)** is Windows-only and will not play audio in a remote user's browser on Linux cloud servers; Skillora degrades gracefully with a clear notice instead of crashing.
2. **Server-side `PyAudio` recording** cannot access a remote user's microphone and is skipped on Linux in `requirements.txt`; remote users should use **Hold to speak** (Chrome/Edge over HTTPS) or text input.
3. **Database persistence & free-tier limits:** SQLite files reset on ephemeral cloud filesystems, so configure PostgreSQL `DATABASE_URL` on Neon Free. Note that Neon Free enforces storage/compute quotas and scales compute to zero after inactivity (causing a brief cold-start delay on first request), and Streamlit Community Cloud apps sleep when idle.
