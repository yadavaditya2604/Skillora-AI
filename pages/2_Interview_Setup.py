import streamlit as st

from interview_agent import generate_interview_questions
from database import start_interview_session
from interview_state import persist_interview_progress
from question_page_registry import get_question_page


if st.session_state.pop("_start_interview_after_generation", False):
    st.switch_page("pages/10_Practice_Question.py")


st.title("Interview setup", icon=":material/tune:")
st.caption("Prepare a personalized practice session for your target role.")

with st.container(border=True, key="interview_setup_intro"):
    st.badge("STEP 2 · AI INTERVIEW", icon=":material/auto_awesome:", color="violet")
    st.subheader("Set up your interview")
    st.write(
        "Your resume, target role, and experience guide the questions "
        "for this practice session."
    )

# Check whether candidate registration is complete
if "candidate" not in st.session_state:

    st.warning("Please complete candidate registration first.")

    if st.button("Go to Candidate Registration"):
        st.switch_page("pages/1_Candidate_Registration.py")

    st.stop()


candidate = st.session_state["candidate"]


# Candidate information
st.markdown("### Your Interview Profile")

col1, col2 = st.columns(2)

with col1:
    st.metric("Candidate", candidate["name"], border=True)
    st.metric("Target role", candidate["role"], border=True)

with col2:
    st.metric("Experience", candidate["experience"], border=True)
    st.metric("Resume", candidate["resume_name"], border=True)


st.divider()

st.markdown("### Interview Preferences")

voice_gender = st.selectbox(
    "Question Reading Voice",
    ["Male", "Female"]
)

st.caption(
    "You will see one question at a time. "
    "After submitting an answer, you cannot return to the previous question."
)


st.divider()


# Generate interview questions
if st.button(
    "🚀 Generate My Interview Questions",
    width="stretch",
    type="primary",
    icon=":material/auto_awesome:"
):

    try:

        with st.spinner("AI is preparing your personalized interview..."):

            questions = generate_interview_questions(
                candidate["name"],
                candidate["role"],
                candidate["experience"],
                candidate["resume_text"]
            )

            if not questions:
                st.error("AI could not generate interview questions. Please try again.")
                st.stop()

            question_list = [
                line.strip()
                for line in questions.split("\n")
                if line.strip()
            ]

            if not question_list:
                st.error("No valid questions were generated. Please try again.")
                st.stop()

            # Save interview questions
            st.session_state["interview_questions"] = questions

            # Initialize interview progress
            st.session_state["current_question"] = 0
            st.session_state["answers"] = {}
            st.session_state["evaluations"] = {}
            st.session_state["show_evaluation"] = False
            st.session_state["active_recording"] = None
            st.session_state.pop("active_recording_context", None)
            st.session_state["auto_read_question"] = 0
            st.session_state["question_timer_index"] = None
            st.session_state["question_timer_started_at"] = None
            st.session_state["timer_expiry_requested"] = None
            st.session_state["timer_expiry_handled"] = None
            st.session_state["scroll_to_question"] = None
            st.session_state.pop("pending_transcription", None)
            st.session_state.pop("practice_pending_transcription", None)
            st.session_state["practice_answer"] = ""
            st.session_state["practice_evaluation"] = ""
            st.session_state["practice_completed"] = False
            st.session_state.pop("practice_hold_consumed", None)
            for key in list(st.session_state.keys()):
                if isinstance(key, str) and key.startswith((
                    "answer_",
                    "locked_answer_",
                    "hold_to_speak_",
                    "hold_to_speak_consumed_"
                )):
                    st.session_state.pop(key, None)

            # Save voice preference
            st.session_state["voice_gender"] = voice_gender

            # Create interview session in database
            session_id = start_interview_session(
                candidate["email"],
                len(question_list),
                owner_email=(st.session_state.get("user") or {}).get("email")
            )

            st.session_state["interview_session_id"] = session_id
            st.session_state["interview_session_completed"] = False
            persist_interview_progress()

        st.success(
            f"{len(question_list)} personalized interview questions generated!"
        )

        st.session_state["_start_interview_after_generation"] = True
        st.rerun()

    except Exception as error:
        st.error(f"Interview Setup Error: {error}")


# Show previously generated questions if available
if "interview_questions" in st.session_state:

    st.divider()
    questions = st.session_state["interview_questions"]

    question_list = [
        line.strip()
        for line in questions.split("\n")
        if line.strip()
    ]

    st.info(
        f"Your interview contains {len(question_list)} personalized questions "
        "plus one untimed practice question shown first. The practice answer "
        "is not included in your results."
    )

    if st.button("Continue Interview", width="stretch"):
        if not st.session_state.get("practice_completed", False):
            st.switch_page("pages/10_Practice_Question.py")
        else:
            current = st.session_state.get("current_question", 0)
            current_question_page = get_question_page(current)
            if current_question_page is not None:
                st.switch_page(current_question_page)
            else:
                st.error("The current question page is not available. Generate the interview again.")
