import base64
import time

import streamlit as st

from browser_recorder import browser_recorder_button
from browser_speech import browser_question_speech
from common import render_interview_exit_button
from hold_to_speak import hold_to_speak_button
from interview_agent import evaluate_answer, is_ai_error
from interview_state import persist_interview_progress
from question_page_registry import get_question_page
from voice_handler import stop_speaking, transcribe_wav_bytes


PRACTICE_QUESTION = "Tell me about yourself and what interests you about this role."


def _append_transcription(existing, transcription):
    existing = (existing or "").rstrip()
    transcription = (transcription or "").strip()
    if not transcription:
        return existing
    return f"{existing}\n{transcription}" if existing else transcription


def _read_practice_capture():
    component_state = st.session_state.get("hold_to_speak_practice", {})
    capture = component_state.get("capture", {})
    if not isinstance(capture, dict):
        capture = {}
    return {
        "holding": bool(capture.get("holding", False)),
        "finished": bool(capture.get("finished", True)),
        "transcript": capture.get("transcript", "") or "",
        "error": capture.get("error", "") or "",
        "capture_id": capture.get("captureId", "") or "",
    }


def _reset_practice_capture():
    component_key = "hold_to_speak_practice"
    if component_key in st.session_state:
        st.session_state[component_key] = {"capture": {
            "holding": False,
            "transcript": "",
            "finished": True,
            "error": "",
            "captureId": "",
        }}


def _reset_practice_recorder():
    component_key = "browser_recorder_practice"
    if component_key in st.session_state:
        st.session_state[component_key] = {"capture": {
            "recording": False,
            "finished": True,
            "audioBase64": "",
            "error": "",
            "captureId": "",
        }}


def _read_practice_recorder():
    component_state = st.session_state.get("browser_recorder_practice", {})
    capture = component_state.get("capture", {}) if isinstance(component_state, dict) else {}
    if not isinstance(capture, dict):
        capture = {}
    return {
        "recording": bool(capture.get("recording", False)),
        "finished": bool(capture.get("finished", True)),
        "audio_base64": capture.get("audioBase64", "") or "",
        "error": capture.get("error", "") or "",
        "capture_id": capture.get("captureId", "") or "",
    }


def _on_practice_answer_change():
    st.session_state["practice_evaluation"] = ""
    persist_interview_progress()


user = st.session_state.get("user")
if not user or not user.get("email"):
    st.warning("Please log in to access the interview warm-up.")
    st.page_link("pages/0_Login.py", label="Go to Login", icon=":material/login:")
    st.stop()


if "candidate" not in st.session_state or "interview_questions" not in st.session_state:
    st.info("Generate your personalized interview questions to open the practice question.")
    if st.button("Go to interview setup", type="primary"):
        st.switch_page("pages/2_Interview_Setup.py")
    st.stop()

candidate = st.session_state["candidate"]
questions = [
    line.strip()
    for line in st.session_state["interview_questions"].splitlines()
    if line.strip()
]
if not questions:
    st.warning("No interview questions are available. Generate them again to continue.")
    if st.button("Return to interview setup", type="primary"):
        st.switch_page("pages/2_Interview_Setup.py")
    st.stop()

render_interview_exit_button("warmup")

st.badge("AUDIO & MIC CHECK · UNTIMED", icon=":material/science:", color="violet")
st.title("Interview warm-up")
st.caption("Test browser voice playback, Start/Stop recording, Hold-to-Speak, or typing before your timed questions begin.")

with st.container(border=True, key="practice_question_card"):
    st.badge(
        "WARM-UP · PRACTICE QUESTION",
        icon=":material/chat_bubble_outline:",
        color="violet"
    )
    st.subheader(PRACTICE_QUESTION)
    st.caption("Untimed · Practice only · Not included in your interview results")


def _render_practice_audio_control():
    st.session_state.setdefault("audio_enabled", True)
    audio_enabled = bool(st.session_state.get("audio_enabled", True))
    stop_nonce = int(st.session_state.get("speech_stop_nonce_practice", 0))
    replay_nonce = int(st.session_state.get("speech_replay_nonce_practice", 0))

    col_sp, col_tog = st.columns([3.4, 1.1], gap="small", vertical_alignment="center")
    with col_sp:
        browser_question_speech(
            key="speech_player_practice",
            text=PRACTICE_QUESTION,
            voice_gender=st.session_state.get("voice_gender", "Male"),
            auto_play_key="",
            replay_nonce=replay_nonce,
            stop_nonce=stop_nonce,
            audio_enabled=audio_enabled,
        )
    with col_tog:
        toggled = st.toggle(
            "Audio on",
            value=audio_enabled,
            key="audio_toggle_practice",
            help="Automatically read interview questions aloud in your browser.",
        )
        if toggled != audio_enabled:
            st.session_state["audio_enabled"] = toggled
            if not toggled:
                st.session_state["speech_stop_nonce_practice"] = stop_nonce + 1
            st.rerun()


_render_practice_audio_control()

capture = _read_practice_capture()
rec_capture = _read_practice_recorder()
capture_notice = capture["error"]
rec_notice = rec_capture["error"]

if capture["finished"] and capture["transcript"]:
    capture_token = capture["capture_id"] or (
        "legacy:" + capture["transcript"].strip()
    )
    if st.session_state.get("practice_hold_consumed") != capture_token:
        st.session_state["practice_answer"] = _append_transcription(
            st.session_state.get("practice_answer", ""),
            capture["transcript"]
        )
        st.session_state["practice_hold_consumed"] = capture_token
    _reset_practice_capture()

if rec_capture["finished"]:
    if rec_capture["error"]:
        _reset_practice_recorder()
    elif rec_capture["audio_base64"]:
        rec_token = rec_capture["capture_id"] or f"prec-{hash(rec_capture['audio_base64'][:64])}"
        if st.session_state.get("recorder_consumed_practice") != rec_token:
            st.session_state["recorder_consumed_practice"] = rec_token
            _reset_practice_recorder()
            try:
                wav_bytes = base64.b64decode(rec_capture["audio_base64"])
                with st.spinner("Converting your speech to text..."):
                    spoken = transcribe_wav_bytes(wav_bytes)
                if spoken and not spoken.startswith("ERROR:"):
                    st.session_state["practice_answer"] = _append_transcription(
                        st.session_state.get("practice_answer", ""),
                        spoken,
                    )
                    persist_interview_progress()
                else:
                    rec_notice = spoken or "Could not transcribe the recording."
            except Exception as error:
                rec_notice = f"Transcription error: {error}"
        else:
            _reset_practice_recorder()

if st.session_state.get("practice_pending_transcription"):
    transcription = st.session_state.pop("practice_pending_transcription")
    st.session_state["practice_answer"] = _append_transcription(
        st.session_state.get("practice_answer", ""),
        transcription
    )

with st.container(border=True, key="interview_answer_panel_practice"):
    if capture_notice:
        st.error(capture_notice)
    if rec_notice:
        st.error(rec_notice)

    st.markdown("#### :material/edit_note: Your warm-up response")
    st.text_area(
        "Type your answer below",
        height=160,
        placeholder="Write a short practice answer, or test either voice control below.",
        key="practice_answer",
        on_change=_on_practice_answer_change,
        label_visibility="collapsed"
    )
    persist_interview_progress()

    rec_pending = rec_capture["recording"] or not rec_capture["finished"]
    hold_pending = capture["holding"] or not capture["finished"]
    voice_col, hold_col = st.columns(2, gap="small", vertical_alignment="bottom")
    with voice_col:
        browser_recorder_button(
            key="browser_recorder_practice",
            disabled=hold_pending,
        )
    with hold_col:
        hold_to_speak_button(
            key="hold_to_speak_practice",
            disabled=rec_pending,
        )

    if rec_capture["recording"]:
        st.caption("Recording in your browser. Click Stop recording to transcribe your practice answer.")
    elif not rec_capture["finished"]:
        st.caption("Transcribing your recorded practice answer…")
    elif hold_pending:
        st.caption("Speak while holding the voice button; release it to finish transcription.")
    else:
        st.caption("Use Start/Stop recording or hold the adjacent voice button while speaking.")

if st.session_state.get("practice_evaluation"):
    with st.container(border=True, key="practice_feedback_card"):
        st.markdown("### Practice feedback")
        st.markdown(st.session_state["practice_evaluation"])

if st.button(
    "Get practice feedback",
    icon=":material/auto_awesome:",
    width="stretch",
    disabled=(rec_pending or hold_pending),
    key="evaluate_practice_answer"
):
    answer = st.session_state.get("practice_answer", "").strip()
    if not answer:
        st.warning("Type or record a practice answer first.")
    else:
        try:
            with st.spinner("Preparing practice feedback..."):
                practice_feedback = evaluate_answer(
                    PRACTICE_QUESTION,
                    answer,
                    candidate["role"],
                    candidate["experience"],
                    profession_category=candidate.get("profession_category"),
                )
            if is_ai_error(practice_feedback):
                st.error(
                    practice_feedback
                    if isinstance(practice_feedback, str) and practice_feedback.strip()
                    else "Practice feedback could not be generated. Please try again."
                )
            else:
                st.session_state["practice_evaluation"] = practice_feedback
                persist_interview_progress()
                st.rerun()
        except Exception as error:
            st.error(f"Practice feedback could not be generated: {error}")

st.divider()
st.caption(
    "When you're ready, start the personalized interview. Your timed questions "
    "will begin at Question 1."
)
if st.button(
    "Start interview",
    type="primary",
    icon=":material/arrow_forward:",
    width="stretch",
    disabled=(rec_pending or hold_pending),
    key="start_personalized_interview"
):
    if st.session_state.get("question_audio_index") is not None:
        stop_speaking()
        st.session_state["question_audio_index"] = None
        st.session_state["question_playback_id"] = None
        st.session_state["question_audio_ends_at"] = None
    st.session_state["practice_completed"] = True
    st.session_state["current_question"] = 0
    st.session_state["show_evaluation"] = False
    st.session_state["auto_read_question"] = 0
    st.session_state["question_timer_index"] = None
    st.session_state["question_timer_elapsed"] = 0.0
    st.session_state["question_timer_started_at"] = None
    st.session_state["timer_expiry_requested"] = None
    st.session_state["timer_expiry_handled"] = None
    st.session_state["scroll_to_question"] = 0
    persist_interview_progress()
    first_question_page = get_question_page(0)
    if first_question_page is None:
        st.error("The first interview question page is unavailable. Please return to setup.")
    else:
        st.switch_page(first_question_page)
