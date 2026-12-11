from datetime import datetime
import json
import time

import streamlit as st

from database import (
    get_candidate_by_email,
    get_interview_session_by_id,
    get_latest_interview_session,
    get_saved_resume_by_email,
    get_session_details,
    save_interview_session_state,
)
from profession_catalog import infer_profession_category


def _sync_saved_resume(user_email, candidate=None):
    """Ensure st.session_state['saved_resume'] reflects the user's latest saved PDF resume."""
    if not user_email:
        return None
    if candidate and candidate.get("resume_text") and str(candidate.get("resume_name", "")).lower() != "no resume provided":
        saved = {
            "resume_name": candidate.get("resume_name", "Resume.pdf"),
            "resume_text": candidate["resume_text"],
        }
        st.session_state["saved_resume"] = saved
        return saved
    saved = get_saved_resume_by_email(user_email)
    if saved:
        st.session_state["saved_resume"] = saved
    return saved
def _integer_keyed_mapping(value):
    result = {}
    for key, item in (value or {}).items():
        try:
            result[int(key)] = item
        except (TypeError, ValueError):
            continue
    return result


def _build_candidate_snapshot():
    candidate = st.session_state.get("candidate") or {}
    if not candidate:
        return {}
    role = candidate.get("role", "")
    return {
        "name": candidate.get("name", ""),
        "email": candidate.get("email", ""),
        "role": role,
        "profession_category": candidate.get("profession_category") or infer_profession_category(role),
        "experience": candidate.get("experience", ""),
        "skills": candidate.get("skills", ""),
        "use_resume": bool(candidate.get("use_resume", bool(candidate.get("resume_text")))),
        "resume_name": candidate.get("resume_name", ""),
        "resume_text": candidate.get("resume_text", ""),
    }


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
        "interview_difficulty": st.session_state.get(
            "interview_difficulty", "Standard (Experience-matched)"
        ),
        "candidate_profile": _build_candidate_snapshot(),
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "question_timer_index": st.session_state.get("question_timer_index"),
        "question_timer_elapsed": float(
            st.session_state.get("question_timer_elapsed") or 0.0
        ),
        "question_timer_started_at": st.session_state.get(
            "question_timer_started_at"
        ),
        "timer_expiry_requested": st.session_state.get("timer_expiry_requested"),
        "timer_expiry_handled": st.session_state.get("timer_expiry_handled"),
        "auto_read_question": st.session_state.get("auto_read_question"),
        "question_audio_index": None,
        "question_playback_id": None,
        "question_audio_ends_at": None,
        "pending_transcription": st.session_state.get("pending_transcription"),
        "scroll_to_question": st.session_state.get("scroll_to_question"),
        "interview_session_completed": bool(
            st.session_state.get("interview_session_completed", False)
        ),
        "final_interview_analysis": st.session_state.get(
            "final_interview_analysis", ""
        ),
        "practice_answer": st.session_state.get("practice_answer", ""),
        "practice_evaluation": st.session_state.get("practice_evaluation", ""),
        "practice_completed": bool(st.session_state.get("practice_completed", False)),
        "practice_pending_transcription": st.session_state.get(
            "practice_pending_transcription"
        ),
    }
    save_interview_session_state(session_id, state)


def clear_active_interview_state():
    """Clear active interview state keys without signing out or deleting profile."""
    for key in (
        "interview_session_id",
        "interview_questions",
        "current_question",
        "answers",
        "evaluations",
        "show_evaluation",
        "question_timer_index",
        "question_timer_elapsed",
        "question_timer_started_at",
        "timer_expiry_requested",
        "timer_expiry_handled",
        "auto_read_question",
        "question_audio_index",
        "question_playback_id",
        "question_audio_ends_at",
        "pending_transcription",
        "practice_pending_transcription",
        "scroll_to_question",
        "interview_session_completed",
        "final_interview_analysis",
        "final_interview_analysis_error",
        "_final_interview_analysis_attempted",
        "practice_answer",
        "practice_evaluation",
        "practice_completed",
        "practice_hold_consumed",
        "report_path",
        "report_pdf_bytes",
        "report_session_id",
        "active_recording",
        "active_recording_context",
    ):
        st.session_state.pop(key, None)

    for key in list(st.session_state.keys()):
        if isinstance(key, str) and key.startswith((
            "answer_",
            "locked_answer_",
            "hold_to_speak_",
            "hold_to_speak_consumed_",
            "browser_recorder_",
            "recorder_consumed_",
            "speech_player_",
            "_auto_speech_token_",
            "_audio_pending_since_",
            "speech_replay_nonce_",
            "speech_stop_nonce_",
            "audio_toggle_",
            "confirm_finish_",
        )):
            st.session_state.pop(key, None)


def _apply_session_to_state(session, user_email):
    if not session or session.get("status") != "In Progress":
        return False

    try:
        state = json.loads(session.get("state_json") or "{}")
    except (TypeError, json.JSONDecodeError):
        state = {}

    if bool(state.get("interview_session_completed", False)):
        return False

    questions = state.get("interview_questions")
    session_candidate_email = (
        session.get("candidate_email") or ""
    ).strip().lower()
    if not questions or session_candidate_email != user_email:
        return False

    snapshot = state.get("candidate_profile") or {}
    if snapshot and (snapshot.get("email") or "").strip().lower() == user_email:
        candidate = dict(snapshot)
    else:
        candidate = get_candidate_by_email(user_email)
        if candidate:
            candidate.setdefault(
                "profession_category",
                infer_profession_category(candidate.get("role", ""))
            )
            candidate.setdefault(
                "use_resume",
                bool(candidate.get("resume_text"))
            )
            candidate.setdefault("skills", "")

    if not candidate:
        return False

    clear_active_interview_state()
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
    st.session_state["interview_difficulty"] = state.get(
        "interview_difficulty", "Standard (Experience-matched)"
    )
    st.session_state["question_timer_index"] = state.get(
        "question_timer_index"
    )
    st.session_state["question_timer_elapsed"] = float(
        state.get("question_timer_elapsed") or 0.0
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
    st.session_state["interview_session_completed"] = False
    st.session_state["final_interview_analysis"] = state.get(
        "final_interview_analysis", ""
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

    _sync_saved_resume(user_email, candidate)
    return True


def restore_interview_progress(user):
    if not user:
        return False

    user_email = (user.get("email") or "").strip().lower()
    if not user_email:
        return False

    if "saved_resume" not in st.session_state:
        _sync_saved_resume(user_email, st.session_state.get("candidate"))

    if st.session_state.get("interview_session_id"):
        return False

    session = get_latest_interview_session(owner_email=user_email)
    if session and _apply_session_to_state(session, user_email):
        return True

    if "candidate" not in st.session_state and user_email:
        candidate = get_candidate_by_email(user_email)
        if candidate:
            candidate.setdefault(
                "profession_category",
                infer_profession_category(candidate.get("role", ""))
            )
            candidate.setdefault("use_resume", bool(candidate.get("resume_text")))
            candidate.setdefault("skills", "")
            saved = _sync_saved_resume(user_email, candidate)
            if saved and not candidate.get("resume_text"):
                candidate["resume_name"] = saved["resume_name"]
                candidate["resume_text"] = saved["resume_text"]
            st.session_state["candidate"] = candidate

    return False


def load_completed_session_for_results(user, session_id):
    """Load a completed owned interview session into session_state for viewing Results & PDF."""
    if not user or not session_id:
        return False
    user_email = (user.get("email") or "").strip().lower()
    if not user_email:
        return False

    session = get_interview_session_by_id(session_id, owner_email=user_email)
    if not session:
        return False
    if (session.get("candidate_email") or "").strip().lower() != user_email:
        return False

    try:
        state = json.loads(session.get("state_json") or "{}")
    except (TypeError, json.JSONDecodeError):
        state = {}

    questions = state.get("interview_questions") or ""
    question_list = [q.strip() for q in str(questions).splitlines() if q.strip()]
    answers = _integer_keyed_mapping(state.get("answers"))
    evaluations = _integer_keyed_mapping(state.get("evaluations"))

    if not answers:
        details = get_session_details(session_id, owner_email=user_email)
        if details and not question_list:
            question_list = [d[0] or f"Question {i+1}" for i, d in enumerate(details)]
            questions = "\n".join(question_list)
        for idx, (_q, ans, ev, _ts) in enumerate(details):
            if ans:
                answers[idx] = ans
            if ev:
                evaluations[idx] = ev

    snapshot = state.get("candidate_profile") or {}
    if snapshot and (snapshot.get("email") or "").strip().lower() == user_email:
        candidate = dict(snapshot)
    else:
        candidate = get_candidate_by_email(user_email) or {
            "name": user.get("name", "Candidate"),
            "email": user_email,
            "role": "Practice Interview",
            "experience": "Not specified",
            "resume_name": "No resume provided",
            "resume_text": "",
        }
    candidate.setdefault("profession_category", infer_profession_category(candidate.get("role", "")))

    clear_active_interview_state()
    st.session_state["candidate"] = candidate
    st.session_state["interview_session_id"] = session["session_id"]
    st.session_state["interview_questions"] = questions
    st.session_state["answers"] = answers
    st.session_state["evaluations"] = evaluations
    st.session_state["current_question"] = max(0, len(question_list) - 1) if question_list else 0
    st.session_state["interview_session_completed"] = True
    st.session_state["final_interview_analysis"] = state.get("final_interview_analysis", "")
    st.session_state["practice_completed"] = True
    st.session_state["results_session_date"] = session.get("started_at", "")
    _sync_saved_resume(user_email, candidate)
    return True


def restore_interview_session_by_id(user, session_id):
    """Explicitly restore a specific In-Progress saved interview owned by user."""
    if not user or not session_id:
        return False
    user_email = (user.get("email") or "").strip().lower()
    if not user_email:
        return False

    session = get_interview_session_by_id(session_id, owner_email=user_email)
    return _apply_session_to_state(session, user_email)


def pause_question_timer():
    """Freeze running timer seconds into question_timer_elapsed and pause."""
    started_at = st.session_state.get("question_timer_started_at")
    if started_at is None:
        return False

    elapsed = float(st.session_state.get("question_timer_elapsed") or 0.0)
    st.session_state["question_timer_elapsed"] = elapsed + max(
        0.0, time.time() - float(started_at)
    )
    st.session_state["question_timer_started_at"] = None
    return True
