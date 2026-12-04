import json

import streamlit as st

from database import (
    get_candidate_by_email,
    get_latest_interview_session,
    save_interview_session_state,
)


def _integer_keyed_mapping(value):
    result = {}
    for key, item in (value or {}).items():
        try:
            result[int(key)] = item
        except (TypeError, ValueError):
            continue
    return result


def persist_interview_progress():
    session_id = st.session_state.get("interview_session_id")
    questions = st.session_state.get("interview_questions")
    if not session_id or not questions:
        return

    drafts = {
        key: value
        for key, value in st.session_state.items()
        if isinstance(key, str)
        and key.startswith("answer_")
        and isinstance(value, str)
    }
    state = {
        "interview_questions": questions,
        "current_question": int(st.session_state.get("current_question", 0)),
        "answers": st.session_state.get("answers", {}),
        "evaluations": st.session_state.get("evaluations", {}),
        "draft_answers": drafts,
        "show_evaluation": bool(st.session_state.get("show_evaluation", False)),
        "voice_gender": st.session_state.get("voice_gender", "Male"),
        "question_timer_index": st.session_state.get("question_timer_index"),
        "question_timer_started_at": st.session_state.get(
            "question_timer_started_at"
        ),
        "timer_expiry_requested": st.session_state.get("timer_expiry_requested"),
        "timer_expiry_handled": st.session_state.get("timer_expiry_handled"),
        "auto_read_question": st.session_state.get("auto_read_question"),
        "pending_transcription": st.session_state.get("pending_transcription"),
        "scroll_to_question": st.session_state.get("scroll_to_question"),
        "interview_session_completed": bool(
            st.session_state.get("interview_session_completed", False)
        ),
        "practice_answer": st.session_state.get("practice_answer", ""),
        "practice_evaluation": st.session_state.get("practice_evaluation", ""),
        "practice_completed": bool(st.session_state.get("practice_completed", False)),
        "practice_pending_transcription": st.session_state.get(
            "practice_pending_transcription"
        ),
    }
    save_interview_session_state(session_id, state)


def restore_interview_progress(user):
    if not user:
        return False

    if st.session_state.get("interview_session_id"):
        return False

    user_email = (user.get("email") or "").strip()
    session = get_latest_interview_session(
        owner_email=user_email,
        candidate_email=user_email
    )

    if session:
        try:
            state = json.loads(session.get("state_json") or "{}")
        except (TypeError, json.JSONDecodeError):
            state = {}

        questions = state.get("interview_questions")
        candidate = get_candidate_by_email(session.get("candidate_email"))
        if questions and candidate:
            st.session_state["candidate"] = candidate
            st.session_state["interview_questions"] = questions
            st.session_state["interview_session_id"] = session["session_id"]
            st.session_state["current_question"] = int(
                state.get("current_question", 0)
            )
            st.session_state["answers"] = _integer_keyed_mapping(
                state.get("answers")
            )
            st.session_state["evaluations"] = _integer_keyed_mapping(
                state.get("evaluations")
            )
            st.session_state["show_evaluation"] = bool(
                state.get("show_evaluation", False)
            )
            st.session_state["voice_gender"] = state.get("voice_gender", "Male")
            st.session_state["question_timer_index"] = state.get(
                "question_timer_index"
            )
            st.session_state["question_timer_started_at"] = state.get(
                "question_timer_started_at"
            )
            st.session_state["timer_expiry_requested"] = state.get(
                "timer_expiry_requested"
            )
            st.session_state["timer_expiry_handled"] = state.get(
                "timer_expiry_handled"
            )
            st.session_state["auto_read_question"] = state.get(
                "auto_read_question"
            )
            st.session_state["scroll_to_question"] = state.get(
                "scroll_to_question"
            )
            st.session_state["interview_session_completed"] = (
                session.get("status") == "Completed"
                or bool(state.get("interview_session_completed", False))
            )
            st.session_state["active_recording"] = None
            st.session_state["practice_answer"] = state.get("practice_answer", "")
            st.session_state["practice_evaluation"] = state.get(
                "practice_evaluation", ""
            )
            st.session_state["practice_completed"] = bool(
                state.get("practice_completed", False)
            )

            pending_transcription = state.get("pending_transcription")
            if pending_transcription:
                st.session_state["pending_transcription"] = pending_transcription

            practice_pending_transcription = state.get(
                "practice_pending_transcription"
            )
            if practice_pending_transcription:
                st.session_state["practice_pending_transcription"] = (
                    practice_pending_transcription
                )

            for key, value in (state.get("draft_answers") or {}).items():
                if key.startswith("answer_") and isinstance(value, str):
                    st.session_state[key] = value

            return True

    if "candidate" not in st.session_state and user_email:
        candidate = get_candidate_by_email(user_email)
        if candidate:
            st.session_state["candidate"] = candidate

    return False
