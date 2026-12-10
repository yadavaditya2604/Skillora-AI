import streamlit as st

from common import (
    render_footer,
    render_support_chatbot,
    render_top_nav,
    setup_page,
)
from dashboard_page import dashboard_page
from interview_state import (
    pause_question_timer,
    persist_interview_progress,
    restore_interview_progress,
)
from question_page_registry import (
    PRACTICE_URL_PATH,
    QUESTION_URL_PREFIX,
    build_question_pages,
)


setup_page()
restore_interview_progress(st.session_state.get("user"))

registered_authenticated = bool(st.session_state.get("user"))

if registered_authenticated:
    interview_questions = [
        line.strip()
        for line in st.session_state.get("interview_questions", "").splitlines()
        if line.strip()
    ]
    question_pages = build_question_pages(len(interview_questions))
    pages = [
        dashboard_page,
        st.Page("pages/1_Candidate_Registration.py", title="Profile", icon="👤"),
        st.Page("pages/2_Interview_Setup.py", title="Interview setup", icon="🤖"),
        st.Page(
            "pages/3_Interview_Test.py",
            title="Interview",
            icon="📝",
            url_path="interview",
            visibility="hidden"
        ),
        st.Page(
            "pages/10_Practice_Question.py",
            title="Practice question",
            icon=":material/science:",
            url_path=PRACTICE_URL_PATH,
            visibility="hidden"
        ),
        *question_pages,
        st.Page("pages/4_Results.py", title="Results", icon="🏆"),
        st.Page("pages/5_Interview_History.py", title="History", icon="📚"),
        st.Page("pages/6_Privacy_Policy.py", title="Privacy Policy", icon=":material/lock:"),
        st.Page("pages/8_Terms_of_Service.py", title="Terms & Conditions", icon=":material/description:"),
        st.Page("pages/11_Cookie_Policy.py", title="Cookie Policy", icon=":material/cookie:"),
        st.Page("pages/7_Cookie_Settings.py", title="Cookie Settings", icon=":material/tune:"),
        st.Page("pages/9_Data_Deletion.py", title="Data Rights", icon=":material/shield_person:"),
        st.Page("pages/12_Help_Support.py", title="Help & Support", icon=":material/help:"),
        st.Page("pages/13_Legal_Policies.py", title="Legal & Policies", icon=":material/gavel:")
    ]
else:
    build_question_pages(0)
    pages = [
        st.Page("pages/0_Home.py", title="Home", icon="🏠", default=True),
        st.Page("pages/0_Login.py", title="Log in", icon="🔐"),
        st.Page("pages/0_Signup.py", title="Create account", icon="✨"),
        st.Page("pages/6_Privacy_Policy.py", title="Privacy Policy", icon=":material/lock:"),
        st.Page("pages/8_Terms_of_Service.py", title="Terms & Conditions", icon=":material/description:"),
        st.Page("pages/11_Cookie_Policy.py", title="Cookie Policy", icon=":material/cookie:"),
        st.Page("pages/7_Cookie_Settings.py", title="Cookie Settings", icon=":material/tune:"),
        st.Page("pages/9_Data_Deletion.py", title="Data Rights", icon=":material/shield_person:"),
        st.Page("pages/12_Help_Support.py", title="Help & Support", icon=":material/help:"),
        st.Page("pages/13_Legal_Policies.py", title="Legal & Policies", icon=":material/gavel:")
    ]

pg = st.navigation(pages, position="hidden")

# Stop an open microphone cleanly if the user leaves interview audio pages.
current_page_path = getattr(pg, "url_path", "")
normalized_page_path = current_page_path.strip("/").casefold()
is_interview_page = (
    normalized_page_path == "interview"
    or normalized_page_path.startswith(QUESTION_URL_PREFIX)
    or normalized_page_path == PRACTICE_URL_PATH
)
active_recording = st.session_state.get("active_recording")
if (
    active_recording is not None
    and not (
        normalized_page_path.startswith(QUESTION_URL_PREFIX)
        or normalized_page_path == PRACTICE_URL_PATH
    )
):
    try:
        from voice_handler import stop_recording

        transcription = stop_recording(active_recording)
        if transcription and not transcription.startswith("ERROR:"):
            context = st.session_state.get("active_recording_context")
            pending_key = (
                "practice_pending_transcription"
                if context == "practice"
                else "pending_transcription"
            )
            st.session_state[pending_key] = transcription
    except Exception:
        pass
    st.session_state["active_recording"] = None
    st.session_state.pop("active_recording_context", None)
    persist_interview_progress()

if not is_interview_page:
    audio_changed = False
    if st.session_state.get("question_audio_index") is not None:
        from voice_handler import stop_speaking

        stop_speaking()
        st.session_state["question_audio_index"] = None
        st.session_state["question_playback_id"] = None
        st.session_state["question_audio_ends_at"] = None
        audio_changed = True
    timer_paused = pause_question_timer()
    if audio_changed or timer_paused:
        persist_interview_progress()
    render_top_nav(dashboard_page, current_path=normalized_page_path)
try:
    pg.run()
finally:
    if not is_interview_page:
        render_footer(
            dashboard_page,
            authenticated=registered_authenticated
        )
        render_support_chatbot()
