import streamlit as st

_POLICY_INTRO_NOTE = (
    "Notice: This Privacy Policy describes how Skillora AI handles profile, resume, and "
    "interview session information in this application. Contact addresses listed below are "
    "illustrative only and are not monitored as a commercial legal desk."
)

st.badge("LEGAL & PRIVACY", icon=":material/lock:", color="blue")
st.title("Privacy Policy")
st.caption("How Skillora AI handles account details, resumes, AI interview responses, and practice records.")

st.info(_POLICY_INTRO_NOTE, icon=":material/info:")

with st.container(border=True, key="legal_card"):
    st.markdown(
        """
### 1. Introduction to Skillora AI
Skillora AI is an AI-powered interview preparation platform designed to help candidates practice structured interviews across technical and non-technical professions, review AI coaching feedback, and generate downloadable assessment summaries. This policy outlines the categories of information used across the platform.

### 2. Account and Profile Information
When you register and configure your profile, Skillora AI stores fields such as your full name, email address, target profession category, specific job role, years of experience, and optional skill focus areas so practice sessions remain organized under your workspace.

### 3. Resume Information
When you choose **Interview with Resume**, text extracted from an uploaded PDF resume is stored with your profile to tailor practice questions to your skills and background. You can also choose **Interview without Resume** at any time without uploading a document.

### 4. Interview Questions and Answers
During active sessions, Skillora AI presents warm-up and role-specific interview prompts and keeps submitted text or transcribed voice responses together with timer progress so an interrupted session can be resumed later.

### 5. AI-Powered Evaluation
Submitted interview responses and role context are sent to configured AI evaluation services (such as Google Gemini) to generate per-question scoring, strengths, improvement suggestions, and overall practice coaching.

### 6. Voice and Microphone Features
Skillora AI supports two audio capabilities:
- **Question Reading (Piper TTS):** Synthesizes spoken audio locally so interview prompts can be read aloud.
- **Voice Input (Microphone Recording & Hold-to-Speak):** Captures spoken answers only when activated by you so speech can be transcribed into the response box.

### 7. Interview History and Reports
Completed and saved in-progress interviews appear in **Dashboard** and **Interview History** so you can revisit past questions, inspect AI feedback, or download multi-page PDF assessment reports for review.

### 8. How Information May Be Used
Information entered on Skillora AI is used solely to:
- Personalize interview questions for selected professions and experience levels.
- Deliver automated coaching feedback and summary PDF reports.
- Maintain saved session progress, history records, and workspace navigation.
- Support troubleshooting and help workflows across the platform.

### 9. Data Security
Skillora AI scopes account records using signed-in user ownership checks, hashes account passwords before local storage, keeps API credentials out of client views, and supports HTTPS transport when deployed behind TLS. Users should avoid entering sensitive financial, government, or confidential third-party data into practice text fields.

### 10. Data Retention
Practice profiles, saved sessions, and evaluation histories remain stored in the application database until you delete individual sessions from Dashboard or Interview History or clear local workspace records during maintenance.

### 11. User Privacy Rights
Account holders should have clear visibility into access, correction, export, and deletion of personal records. See the **Data Rights & Data Deletion** page below for an overview of privacy rights and a non-operational request preview.

### 12. Policy Updates
This Privacy Policy may be updated from time to time as platform features evolve. Material changes in live deployments are reflected with updated policy text and clear notices.

### 13. Contact Information
- **Privacy Contact:** `privacy@skillora.example` *(illustrative contact address — not monitored or operational)*
- **Help & Documentation:** Visit **Help & Support** or **Legal & Policies** from the footer below.
"""
    )

st.space("small")
nav1, nav2, nav3 = st.columns(3, gap="small")
with nav1:
    st.page_link("pages/13_Legal_Policies.py", label="Back to Legal & Policies", icon=":material/gavel:", width="stretch")
with nav2:
    st.page_link("pages/9_Data_Deletion.py", label="Data Rights & Deletion", icon=":material/delete:", width="stretch")
with nav3:
    st.page_link("pages/12_Help_Support.py", label="Help & Support", icon=":material/help:", width="stretch")
