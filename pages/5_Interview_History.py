import re

import streamlit as st

from dashboard_page import dashboard_page
from database import get_interview_history, get_session_details


st.title("Interview history", icon=":material/history:")
st.caption("Review past interview sessions, answers, and AI feedback.")

candidate = st.session_state.get("candidate")
if not candidate:
    st.info("Register a candidate to view interview history.")
    if st.button("Go to Registration"):
        st.switch_page("pages/1_Candidate_Registration.py")
    st.stop()

try:
    history = get_interview_history(candidate["email"])
except Exception as error:
    st.error(f"Could not load interview history: {error}")
    st.stop()

if not history:
    st.info("No interview sessions found for this candidate yet.")
else:
    total_answered = sum(row[7] or 0 for row in history)
    completed = sum(str(row[6]).lower() == "completed" for row in history)

    total_col, completed_col, answered_col = st.columns(3)
    total_col.metric("Interview sessions", len(history), border=True)
    completed_col.metric("Completed", completed, border=True)
    answered_col.metric("Answers submitted", total_answered, border=True)

    st.divider()

    for session_number, row in enumerate(history, start=1):
        session_id, name, email, role, started_at, total_questions, status, answered = row

        with st.container(
            border=True,
            key=f"history_session_{session_number}"
        ):
            title_col, status_col = st.columns([4, 1])
            title_col.markdown(f"### Practice session {session_number}")
            session_status = status or "Unknown"
            status_color = (
                "green" if session_status.lower() == "completed" else
                "orange" if session_status.lower() == "in progress" else
                "gray"
            )
            status_col.badge(
                session_status,
                icon=":material/circle:",
                color=status_color
            )

            date_col, role_col, progress_col = st.columns(3)
            date_col.caption("DATE")
            date_col.write(started_at or "Not available")
            role_col.caption("ROLE")
            role_col.write(role or "Not specified")
            progress_col.caption("ANSWERS")
            progress_col.write(f"{answered or 0} / {total_questions or 0}")

            try:
                details = get_session_details(session_id)
            except Exception as error:
                st.error(f"Could not load this session’s answers: {error}")
                continue

            if not details:
                st.caption("No answer details are available for this session.")
                continue

            scores = []
            for _, _, evaluation, _ in details:
                match = re.search(
                    r"(?im)^\s*(?:\*\*)?\s*score(?:\s+out\s+of\s+10)?\s*:?\s*(\d+(?:\.\d+)?)",
                    str(evaluation or "")
                )
                if match:
                    scores.append(min(float(match.group(1)), 10))

            if scores:
                st.metric(
                    "Average score",
                    f"{sum(scores) / len(scores):.1f}/10",
                    border=True
                )

            with st.expander(
                "View answers and AI feedback",
                icon=":material/description:"
            ):
                for question_number, (question, answer, evaluation, created_at) in enumerate(details, start=1):
                    st.markdown(f"**Question {question_number}**")
                    st.write(question or "Question unavailable")
                    st.markdown("**Answer**")
                    st.write(answer or "No answer recorded")
                    st.markdown("**AI feedback**")
                    st.markdown(evaluation or "No evaluation available.")
                    if question_number < len(details):
                        st.divider()

if st.button(
    "Return to dashboard",
    width="stretch",
    type="primary",
    icon=":material/dashboard:"
):
    st.switch_page(dashboard_page)
