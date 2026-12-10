import streamlit as st

_SUPPORT_INTRO_NOTE = (
    "Notice: Browse the guides below for step-by-step instructions across Skillora AI. "
    "Contact details shown at the bottom are illustrative placeholders and are not actively monitored."
)

st.badge("HELP CENTER", icon=":material/help:", color="blue")
st.title("Help & Support")
st.caption("Guides, interview workflow tips, and troubleshooting references for Skillora AI.")

st.info(_SUPPORT_INTRO_NOTE, icon=":material/info:")

with st.container(border=True, key="legal_card"):
    tab_start, tab_iv, tab_res, tab_fix = st.tabs([
        "Getting Started",
        "Interview Help",
        "Results & History",
        "Troubleshooting",
    ])

    with tab_start:
        st.subheader("Getting Started")
        st.markdown(
            """
#### 1. Creating an Account
Open **Start Interview** or **Create account** from the top navigation bar, enter your full name, email address, and password, then sign in to access your Skillora AI dashboard.

#### 2. Completing a Candidate Profile
Visit **Profile** (`Candidate Profile`) to configure your full name, profession category, primary job role (or custom title), years of experience, and optional focus skills. Saving your profile keeps these defaults synced across sessions.

#### 3. Uploading a Resume
Inside **Profile** or **Interview Setup**, upload a text-based PDF resume (up to 10 MB). Once saved, **Interview Setup** automatically detects your saved PDF so you do not need to re-upload it—or you can switch to **Without Resume** mode anytime.

#### 4. Starting an Interview
Go to **Interview Setup**, choose **With Resume** or **Without Resume**, confirm your profession, experience, voice preference, and difficulty, then click **Start AI Interview**. You begin with an untimed warm-up question before entering the timed interview.
"""
        )

    with tab_iv:
        st.subheader("Interview Help")
        st.markdown(
            """
#### Answering Interview Questions
Questions appear one at a time in forward-only order. Take a moment to read or listen to the question, structure key points clearly, and submit when ready.

#### Using Text Responses
Type directly into the **Your Response** text area. Drafts automatically persist on changes so pausing does not lose typed work.

#### Using Microphone Recording
Click **Start recording**, speak clearly into your microphone, and click **Stop recording** when finished. Transcribed text appends cleanly to your existing typed response without overwriting it.

#### Using Hold-to-Speak
Press and hold **Hold to speak** while speaking in a supported browser, then release to append speech-to-text directly into your answer box.

#### Listening to Questions (Piper TTS)
Piper reads each question aloud automatically (or when clicking **Read aloud**). Click **Stop reading question** anytime to stop audio playback immediately.

#### Understanding the Interview Timer
Each question has a dynamic suggested time allowance displayed in the upper-right corner card. The countdown begins **after** question reading finishes or is stopped, pauses automatically if you click **Exit interview**, and displays a **"Wrap up your answer"** alert in the final 30 seconds.

#### Finishing an Interview
- **Exit interview:** Safely saves current progress, pauses the timer, and returns to the Dashboard so you can continue later.
- **Finish interview:** Lets you end an active session early (after confirmation) and jump straight to **Results** for the questions you answered.
"""
        )

    with tab_res:
        st.subheader("Results & History")
        st.markdown(
            """
#### Understanding AI Scores
Each answered question receives structured feedback and a numeric score out of `10` extracted into **Results** and **Dashboard** analytics. Unanswered/skipped questions are excluded cleanly rather than treated as answered.

#### Viewing Feedback
After completing or finishing an interview—or by clicking **Results / View Results & PDF** in **Dashboard** or **Interview History**—you can review per-question strengths, critique, and overall multi-section AI coaching.

#### Accessing Previous Interviews
Open **Interview History** to resume saved in-progress interviews, filter past sessions by status or resume mode, inspect per-question transcripts, or permanently delete a selected session.

#### Downloading PDF Reports
On the **Results** page, click **Download Multi-Page PDF Report** to export an executive cover summary, score breakdown chart, coaching recommendations, and question-wise assessment.
"""
        )

    with tab_fix:
        st.subheader("Troubleshooting")
        st.markdown(
            """
#### Microphone Issues
- Verify microphone permission is allowed in your browser site settings.
- Avoid activating **Start recording** and **Hold to speak** simultaneously (each locks while the other is running).
- Confirm your local Python environment has PyAudio and SpeechRecognition configured if using server-side recording.

#### Audio Playback Issues
- Ensure system volume/speakers are unmuted and Piper `.onnx` model files exist in the project root.
- If playback stalls or overlaps, click **Stop reading question**, then click **Read aloud**.

#### AI Evaluation Errors (503 / 429)
- Temporary Gemini demand spikes (`503` or `429`) trigger automatic retries; if still busy, saved answers remain intact and you can click **Retry Overall AI Evaluation** cleanly.

#### Resume Upload Issues
- Upload a **text-based PDF** (under 10 MB and not password-protected). Scanned image-only PDFs without selectable text cannot be parsed automatically.

#### Login Issues
- Double-check email spelling and password caps lock. Cookies must be enabled in your browser for session sign-in persistence.
"""
        )

st.space("small")

with st.container(border=True, key="support_demo_contact_card"):
    st.subheader("Contact Information")
    c1, c2 = st.columns(2, gap="medium")
    with c1:
        st.markdown(
            """
- **Support Email:** `support@skillora.example` *(illustrative contact address — not actively monitored)*
- **Support Hours:** Mon–Fri, 09:00–18:00 *(illustrative schedule)*
"""
        )
    with c2:
        st.markdown(
            """
- **Quick Help:** Use **Contact us** in the footer or the floating **Chat with Skillora** helper for interactive platform guidance.
- **Policy Overview:** Visit the **Legal & Policies** hub below to browse all policy pages.
"""
        )

st.space("small")
nav1, nav2 = st.columns(2, gap="small")
with nav1:
    st.page_link("pages/13_Legal_Policies.py", label="Open Legal & Policies Hub", icon=":material/gavel:", width="stretch")
with nav2:
    st.page_link("pages/6_Privacy_Policy.py", label="Privacy Policy", icon=":material/lock:", width="stretch")
