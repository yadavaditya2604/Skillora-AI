import time

import streamlit as st

from common import render_interview_exit_button
from hold_to_speak import hold_to_speak_button
from interview_agent import evaluate_answer, is_ai_error
from interview_state import persist_interview_progress
from question_page_registry import get_question_page
from voice_handler import (
    get_active_playback_id,
    is_speaking,
    start_recording,
    start_speaking,
    stop_recording,
    stop_speaking,
)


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


def _on_practice_answer_change():
    st.session_state["practice_evaluation"] = ""
    persist_interview_progress()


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
st.caption("Test Piper voice playback, Hold-to-Speak, or typing before your timed questions begin.")

with st.container(border=True, key="practice_question_card"):
    st.badge(
        "WARM-UP · PRACTICE QUESTION",
        icon=":material/chat_bubble_outline:",
        color="violet"
    )
    st.subheader(PRACTICE_QUESTION)
    st.caption("Untimed · Practice only · Not included in your interview results")


@st.fragment(run_every=1)
def _render_practice_audio_control():
    audio_index = st.session_state.get("question_audio_index")
    audio_ends_at = st.session_state.get("question_audio_ends_at")
    playback_id = st.session_state.get("question_playback_id")

    if audio_index == "practice":
        still_playing = (
            is_speaking(playback_id)
            if playback_id is not None
            else (audio_ends_at is not None and time.time() < audio_ends_at)
        )
        if not still_playing:
            st.session_state["question_audio_index"] = None
            st.session_state["question_playback_id"] = None
            st.session_state["question_audio_ends_at"] = None
            audio_index = None

    if audio_index == "practice":
        st.badge("Reading warm-up question", icon=":material/volume_up:", color="blue")
        if st.button(
            "Stop reading",
            icon=":material/stop_circle:",
            type="secondary",
            width="stretch",
            key="stop_practice_audio"
        ):
            error = stop_speaking()
            if error:
                st.error(error)
                return
            st.session_state["question_audio_index"] = None
            st.session_state["question_playback_id"] = None
            st.session_state["question_audio_ends_at"] = None
            st.rerun(scope="fragment")
        return

    if audio_index is not None:
        stop_speaking()
        st.session_state["question_audio_index"] = None
        st.session_state["question_playback_id"] = None
        st.session_state["question_audio_ends_at"] = None

    if st.button(
        "Read practice question aloud",
        icon=":material/volume_up:",
        width="stretch",
        key="read_practice_question"
    ):
        playback_duration = start_speaking(
            PRACTICE_QUESTION,
            st.session_state.get("voice_gender", "Male")
        )
        if isinstance(playback_duration, str):
            st.warning(playback_duration)
        else:
            st.session_state["question_audio_index"] = "practice"
            st.session_state["question_playback_id"] = get_active_playback_id()
            st.session_state["question_audio_ends_at"] = (
                time.time() + playback_duration
            )
            st.rerun(scope="fragment")


_render_practice_audio_control()

capture = _read_practice_capture()
capture_notice = capture["error"]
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

if st.session_state.get("practice_pending_transcription"):
    transcription = st.session_state.pop("practice_pending_transcription")
    st.session_state["practice_answer"] = _append_transcription(
        st.session_state.get("practice_answer", ""),
        transcription
    )

with st.container(border=True, key="interview_answer_panel_practice"):
    if capture_notice:
        st.error(capture_notice)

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

    recording = st.session_state.get("active_recording")
    hold_pending = capture["holding"] or not capture["finished"]
    voice_col, hold_col = st.columns(2, gap="small", vertical_alignment="bottom")
    with voice_col:
        recording_clicked = st.button(
            "Stop recording" if recording is not None else "Start recording",
            icon=(":material/stop_circle:" if recording is not None else ":material/mic:"),
            width="stretch",
            key="practice_recording_toggle",
            disabled=hold_pending
        )
    with hold_col:
        hold_to_speak_button(
            key="hold_to_speak_practice",
            disabled=(recording is not None)
        )

    if recording is not None:
        st.caption("Recording is active. Use Stop recording to transcribe your practice answer.")
    elif hold_pending:
        st.caption("Speak while holding the voice button; release it to finish transcription.")
    else:
        st.caption("Use Start/Stop recording or hold the adjacent voice button while speaking.")

    if recording_clicked:
        if recording is not None:
            try:
                with st.spinner("Converting your speech to text..."):
                    transcription = stop_recording(recording)
                st.session_state["active_recording"] = None
                st.session_state.pop("active_recording_context", None)
                if transcription and not transcription.startswith("ERROR:"):
                    st.session_state["practice_pending_transcription"] = transcription
                    persist_interview_progress()
                    st.rerun()
                else:
                    st.error(transcription or "Could not transcribe the recording.")
            except Exception as error:
                st.session_state["active_recording"] = None
                st.session_state.pop("active_recording_context", None)
                st.error(f"Transcription error: {error}")
        else:
            try:
                new_recording = start_recording()
                if isinstance(new_recording, str) and new_recording.startswith("ERROR:"):
                    st.error(new_recording)
                else:
                    st.session_state["active_recording"] = new_recording
                    st.session_state["active_recording_context"] = "practice"
                    st.rerun()
            except Exception as error:
                st.error(f"Recording error: {error}")

if st.session_state.get("practice_evaluation"):
    with st.container(border=True, key="practice_feedback_card"):
        st.markdown("### Practice feedback")
        st.markdown(st.session_state["practice_evaluation"])

if st.button(
    "Get practice feedback",
    icon=":material/auto_awesome:",
    width="stretch",
    disabled=(recording is not None or hold_pending),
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
    disabled=(recording is not None or hold_pending),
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
