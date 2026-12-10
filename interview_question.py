import html
import time

import streamlit as st

from database import save_interview_result
from common import render_interview_exit_button
from hold_to_speak import hold_to_speak_button
from interview_agent import evaluate_answer, extract_score, is_ai_error
from interview_state import pause_question_timer, persist_interview_progress
from profession_catalog import infer_profession_category
from voice_handler import (
    get_active_playback_id,
    is_speaking,
    start_recording,
    start_speaking,
    stop_recording,
    stop_speaking,
)


def estimate_answer_time(question_text):
    words = len(question_text.split())
    complexity_terms = (
        "explain", "describe", "compare", "design", "analyze",
        "architecture", "challenge", "approach", "trade-off", "walk me through"
    )
    complexity_bonus = 15 * sum(
        term in question_text.lower() for term in complexity_terms
    )
    return min(315, max(75, 75 + max(0, words - 8) * 5 + complexity_bonus))


def format_time(seconds):
    minutes, remaining_seconds = divmod(seconds, 60)
    return f"{minutes:02d}:{remaining_seconds:02d}"


def format_spoken_time(seconds):
    minutes, remaining_seconds = divmod(seconds, 60)
    parts = []
    if minutes:
        parts.append(f"{minutes} minute" + ("s" if minutes != 1 else ""))
    if remaining_seconds:
        parts.append(
            f"{remaining_seconds} second" +
            ("s" if remaining_seconds != 1 else "")
        )
    return " and ".join(parts)


def append_transcription(existing_answer, transcription):
    existing = (existing_answer or "").rstrip()
    spoken = (transcription or "").strip()
    if not spoken:
        return existing
    if not existing:
        return spoken
    return f"{existing}\n{spoken}"


def read_hold_capture(question_index):
    component_state = st.session_state.get(f"hold_to_speak_{question_index}", {})
    capture = component_state.get("capture", {})
    if not isinstance(capture, dict):
        capture = {}
    return {
        "holding": bool(capture.get("holding", False)),
        "transcript": capture.get("transcript", "") or "",
        "finished": bool(capture.get("finished", True)),
        "error": capture.get("error", "") or "",
        "capture_id": capture.get("captureId", "") or "",
    }


def reset_hold_capture(question_index):
    component_key = f"hold_to_speak_{question_index}"
    if component_key in st.session_state:
        # Replace the stored value before mounting the component again so a
        # later rerun cannot replay a transcript that was already appended.
        st.session_state[component_key] = {"capture": {
            "holding": False,
            "transcript": "",
            "finished": True,
            "error": "",
            "captureId": "",
        }}


def get_question_timer_elapsed(question_index):
    """Return total active seconds elapsed for question_index, including paused time."""
    if st.session_state.get("question_timer_index") != question_index:
        return 0.0
    elapsed = float(st.session_state.get("question_timer_elapsed") or 0.0)
    started_at = st.session_state.get("question_timer_started_at")
    if started_at is not None:
        elapsed += max(0.0, time.time() - float(started_at))
    return elapsed


@st.fragment(run_every=1)
def render_question_timer(question_index, duration):
    audio_active = st.session_state.get("question_audio_index") == question_index
    timer_for_question = st.session_state.get("question_timer_index") == question_index
    started_at = st.session_state.get("question_timer_started_at")
    saved_elapsed = float(st.session_state.get("question_timer_elapsed") or 0.0)

    if audio_active or not timer_for_question or (started_at is None and saved_elapsed == 0.0):
        with st.container(border=True, key=f"question_timer_card_{question_index}"):
            st.markdown(
                f'<div class="skillora-timer-eyebrow">TIME LIMIT</div>'
                f'<div class="skillora-timer-readout">{format_time(duration)}</div>'
                f'<div class="skillora-timer-note">Starts after reading</div>',
                unsafe_allow_html=True,
            )
        return

    elapsed = int(get_question_timer_elapsed(question_index))
    remaining = max(0, duration - elapsed)
    is_urgent = 0 < remaining <= 30
    urgent_cls = " is-urgent" if is_urgent else ""
    with st.container(border=True, key=f"question_timer_card_{question_index}"):
        st.markdown(
            f'<div class="skillora-timer-eyebrow">TIME REMAINING</div>'
            f'<div class="skillora-timer-readout{urgent_cls}">{format_time(remaining)}</div>',
            unsafe_allow_html=True,
        )
        if is_urgent:
            st.badge("Wrap up your answer", icon=":material/alarm:", color="orange")
    if remaining == 0:
        st.info("Time is up. Finishing your response…")
        if (
            st.session_state.get("timer_expiry_requested") != question_index
            and st.session_state.get("timer_expiry_handled") != question_index
        ):
            st.session_state["timer_expiry_requested"] = question_index
            st.rerun()


def _start_question_timer(question_index, started_at=None):
    timer_index = st.session_state.get("question_timer_index")
    current_started_at = st.session_state.get("question_timer_started_at")

    if timer_index == question_index:
        if current_started_at is not None:
            return False
        # Resume a paused timer without resetting accumulated elapsed time.
        st.session_state["question_timer_started_at"] = (
            time.time() if started_at is None else started_at
        )
        persist_interview_progress()
        return True

    st.session_state["question_timer_index"] = question_index
    st.session_state["question_timer_elapsed"] = 0.0
    st.session_state["question_timer_started_at"] = (
        time.time() if started_at is None else started_at
    )
    st.session_state["timer_expiry_requested"] = None
    st.session_state["timer_expiry_handled"] = None
    persist_interview_progress()
    return True


@st.fragment(run_every=1)
def render_question_audio_control(question_index, speech_text, voice, allow_timer=True):
    audio_index = st.session_state.get("question_audio_index")
    audio_ends_at = st.session_state.get("question_audio_ends_at")
    playback_id = st.session_state.get("question_playback_id")

    if audio_index == question_index:
        still_playing = (
            is_speaking(playback_id)
            if playback_id is not None
            else (audio_ends_at is not None and time.time() < audio_ends_at)
        )
        if not still_playing:
            # Playback genuinely finished; clear audio flags without calling stop_speaking()
            # so Windows hardware drains the entire final word naturally.
            st.session_state["question_audio_index"] = None
            st.session_state["question_playback_id"] = None
            st.session_state["question_audio_ends_at"] = None
            audio_index = None
            if allow_timer and _start_question_timer(question_index):
                st.rerun()

    if audio_index == question_index:
        st.badge("Reading question", icon=":material/volume_up:", color="blue")
        if st.button(
            "Stop reading question",
            icon=":material/stop_circle:",
            type="secondary",
            key=f"stop_question_audio_{question_index}"
        ):
            error = stop_speaking()
            if error:
                st.error(error)
                return
            st.session_state["question_audio_index"] = None
            st.session_state["question_playback_id"] = None
            st.session_state["question_audio_ends_at"] = None
            if allow_timer:
                _start_question_timer(question_index)
            st.rerun()
        return

    if audio_index is not None:
        stop_speaking()
        st.session_state["question_audio_index"] = None
        st.session_state["question_playback_id"] = None
        st.session_state["question_audio_ends_at"] = None

    if allow_timer and st.session_state.get("auto_read_question") != question_index:
        _start_question_timer(question_index)

    if st.button(
        "Read aloud",
        icon=":material/volume_up:",
        type="secondary",
        key=f"read_question_{question_index}"
    ):
        if allow_timer and st.session_state.get("question_timer_index") == question_index:
            pause_question_timer()
        playback_duration = start_speaking(speech_text, voice)
        if isinstance(playback_duration, str):
            st.warning(playback_duration)
            if allow_timer:
                _start_question_timer(question_index)
        else:
            st.session_state["question_audio_index"] = question_index
            st.session_state["question_playback_id"] = get_active_playback_id()
            st.session_state["question_audio_ends_at"] = (
                time.time() + playback_duration
            )
            persist_interview_progress()
            st.rerun()


def _question_page(index):
    from question_page_registry import get_question_page

    return get_question_page(index)


def _evaluate_current_answer(question, answer, candidate, current):
    evaluation = evaluate_answer(
        question,
        answer,
        candidate["role"],
        candidate["experience"],
        profession_category=candidate.get("profession_category"),
    )
    if is_ai_error(evaluation):
        raise RuntimeError(
            evaluation
            if isinstance(evaluation, str) and evaluation.strip()
            else "AI evaluation failed. Please try again."
        )
    st.session_state["answers"][current] = answer
    st.session_state["evaluations"][current] = evaluation
    st.session_state["show_evaluation"] = True
    save_interview_result(
        candidate["email"],
        question,
        answer,
        evaluation,
        st.session_state.get("interview_session_id")
    )
    persist_interview_progress()


def render_interview_question(question_index):
    if "candidate" not in st.session_state or "interview_questions" not in st.session_state:
        st.title("Interview practice", icon=":material/record_voice_over:")
        st.info("Set up your interview first. Each question will have its own page.")
        if st.button("Go to interview setup", type="primary"):
            st.switch_page("pages/2_Interview_Setup.py")
        st.stop()

    candidate = st.session_state["candidate"]
    questions = [
        line.strip()
        for line in st.session_state["interview_questions"].splitlines()
        if line.strip()
    ]
    total_questions = len(questions)
    current = int(st.session_state.get("current_question", 0))

    if (
        st.session_state.get("question_audio_index") is not None
        and st.session_state.get("question_audio_index") != current
    ):
        stop_speaking()
        st.session_state["question_audio_index"] = None
        st.session_state["question_playback_id"] = None
        st.session_state["question_audio_ends_at"] = None

    if not questions:
        st.warning("No interview questions are available. Generate a new interview to continue.")
        if st.button("Return to interview setup", type="primary"):
            st.switch_page("pages/2_Interview_Setup.py")
        st.stop()

    if current >= total_questions or st.session_state.get("interview_session_completed", False):
        st.switch_page("pages/4_Results.py")
        st.stop()

    if question_index != current:
        destination = _question_page(current)
        if destination is not None:
            st.switch_page(destination)
        st.stop()

    question = questions[current]
    question_time = estimate_answer_time(question)
    answer_key = f"answer_{current}"
    hold_capture = read_hold_capture(current)
    st.session_state.setdefault("answers", {})
    st.session_state.setdefault("evaluations", {})
    st.session_state.setdefault("show_evaluation", False)

    role_label = candidate.get("role") or "Interview"
    category_label = candidate.get("profession_category") or infer_profession_category(role_label)
    exp_label = candidate.get("experience") or ""
    answered_count = len(st.session_state["answers"])
    progress_value = (current + 1) / total_questions

    with st.container(key="interview_session_workspace"):
        title_col, actions_col = st.columns([1.6, 1.15], gap="small", vertical_alignment="center")
        with title_col:
            meta_suffix = f" · {exp_label}" if exp_label else ""
            st.markdown(
                f"""
                <div class="skillora-iv-header-meta">
                    <span class="skillora-iv-live-chip">LIVE SESSION</span>
                    <span class="skillora-iv-role-title">{html.escape(str(role_label))}</span>
                    <span class="skillora-iv-submeta">{html.escape(str(category_label) + str(meta_suffix))} · Q{current + 1}/{total_questions} ({answered_count} submitted)</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with actions_col:
            render_interview_exit_button(
                f"question_{current}",
                show_finish=True,
                current_index=current,
                current_question=question,
                answer_key=answer_key,
                answered_count=answered_count,
                total_questions=total_questions,
            )

        if st.session_state.get("scroll_to_question") == current:
            st.session_state.pop("scroll_to_question", None)
            st.html(
                "<script>"
                "const main = window.parent.document.querySelector('section.main');"
                "if (main) main.scrollTo({top: 0, behavior: 'smooth'});"
                "window.parent.scrollTo({top: 0, behavior: 'smooth'});"
                "</script>",
                unsafe_allow_javascript=True
            )

        st.progress(progress_value)

        show_evaluation = (
            current in st.session_state["answers"]
            and st.session_state.get("show_evaluation", False)
        )

        auto_read = st.session_state.get("auto_read_question")
        if (
            not show_evaluation
            and auto_read == current
            and st.session_state.get("question_audio_index") != current
        ):
            st.session_state["auto_read_question"] = None
            playback_duration = start_speaking(
                f"You have {format_spoken_time(question_time)} to answer. "
                f"Question {current + 1}. {question}",
                st.session_state.get("voice_gender", "Male")
            )
            if isinstance(playback_duration, str):
                st.warning(playback_duration)
                _start_question_timer(current)
            else:
                st.session_state["question_audio_index"] = current
                st.session_state["question_playback_id"] = get_active_playback_id()
                st.session_state["question_audio_ends_at"] = (
                    time.time() + playback_duration
                )
                persist_interview_progress()

        speech_prompt = (
            f"You have {format_spoken_time(question_time)} to answer. "
            f"Question {current + 1}. {question}"
        )

        if not show_evaluation:
            with st.container(border=True, key=f"interview_question_card_{current}"):
                q_head_col, timer_col = st.columns([3.8, 1.0], gap="medium", vertical_alignment="top")
                with q_head_col:
                    st.markdown(
                        f'<div class="skillora-iv-qmeta-row">'
                        f'<span class="skillora-iv-qnum-pill">QUESTION {current + 1} OF {total_questions}</span>'
                        f'<span class="skillora-iv-qtime-chip">Suggested time · {format_time(question_time)}</span>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                    st.markdown(f'<div class="skillora-iv-question-text">{html.escape(str(question))}</div>', unsafe_allow_html=True)
                    render_question_audio_control(
                        current,
                        speech_prompt,
                        st.session_state.get("voice_gender", "Male"),
                        allow_timer=True
                    )
                with timer_col:
                    render_question_timer(current, question_time)
        else:
            with st.container(border=True, key=f"interview_question_card_{current}"):
                st.markdown(
                    f'<div class="skillora-iv-qmeta-row">'
                    f'<span class="skillora-iv-qnum-pill">QUESTION {current + 1} OF {total_questions}</span>'
                    f'<span class="skillora-iv-qtime-chip">Submitted</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(f'<div class="skillora-iv-question-text">{question}</div>', unsafe_allow_html=True)
                render_question_audio_control(
                    current,
                    speech_prompt,
                    st.session_state.get("voice_gender", "Male"),
                    allow_timer=False
                )

        # Component state is delivered on rerun. Consume the final browser transcript
        # before the answer widget is instantiated, then reset its persisted value.
        hold_notice = None
        if hold_capture["finished"]:
            if hold_capture["transcript"].strip():
                capture_token = hold_capture["capture_id"] or (
                    "legacy:" + hold_capture["transcript"].strip()
                )
                consumed_key = f"hold_to_speak_consumed_{current}"
                if st.session_state.get(consumed_key) != capture_token:
                    st.session_state[answer_key] = append_transcription(
                        st.session_state.get(answer_key, ""),
                        hold_capture["transcript"]
                    )
                    st.session_state[consumed_key] = capture_token
            if hold_capture["error"]:
                hold_notice = hold_capture["error"]
            if hold_capture["transcript"] or hold_capture["error"]:
                reset_hold_capture(current)

        if "pending_transcription" in st.session_state:
            transcription = st.session_state.pop("pending_transcription")
            st.session_state[answer_key] = append_transcription(
                st.session_state.get(answer_key, ""),
                transcription
            )

        timer_due = (
            st.session_state.get("timer_expiry_requested") == current
            and st.session_state.get("timer_expiry_handled") != current
        )
        hold_capture_pending = (
            hold_capture["holding"] or not hold_capture["finished"]
        )

        if (
            timer_due and not hold_capture_pending
        ):
            answer = st.session_state.get(answer_key, "").strip()
            active_recording = st.session_state.get("active_recording")
            if active_recording is not None:
                try:
                    transcription = stop_recording(active_recording)
                    if transcription and not transcription.startswith("ERROR:"):
                        answer = append_transcription(answer, transcription)
                except Exception:
                    pass
                finally:
                    st.session_state["active_recording"] = None
                    st.session_state.pop("active_recording_context", None)

            try:
                with st.spinner("Time is up — evaluating your answer with AI..."):
                    _evaluate_current_answer(question, answer, candidate, current)
                st.session_state["timer_expiry_requested"] = None
                st.session_state["timer_expiry_handled"] = current
                st.rerun()
            except Exception as error:
                st.error(f"Automatic evaluation failed: {error}")
                st.button(
                    "Retry evaluation",
                    type="primary",
                    icon=":material/refresh:",
                    key=f"retry_auto_eval_{current}"
                )

        submitted_answer = st.session_state["answers"].get(current)
        show_evaluation = (
            current in st.session_state["answers"]
            and st.session_state.get("show_evaluation", False)
        )

        if not show_evaluation:
            with st.container(border=True, key=f"interview_answer_panel_{current}"):
                if hold_notice:
                    st.error(hold_notice)

                is_recording = st.session_state.get("active_recording") is not None
                if is_recording:
                    hint_text = "Recording active — click Stop recording to transcribe."
                elif hold_capture_pending:
                    hint_text = "Listening — release Hold to speak when done."
                else:
                    hint_text = "Type below or use voice controls (appends cleanly)."

                st.markdown(
                    f'<div class="skillora-iv-answer-head">'
                    f'<span class="skillora-iv-answer-label">Your Response</span>'
                    f'<span class="skillora-iv-answer-hint">{hint_text}</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                st.text_area(
                    "Type your answer below",
                    height=172,
                    placeholder="Structure your thoughts clearly and include specific examples where helpful...",
                    key=answer_key,
                    on_change=persist_interview_progress,
                    label_visibility="collapsed"
                )

                persist_interview_progress()

                existing_recording = st.session_state.get("active_recording")

                voice_col, hold_col, submit_col = st.columns(
                    [1, 1, 1.45],
                    gap="small",
                    vertical_alignment="center",
                )
                with voice_col:
                    recording_clicked = st.button(
                        "Stop recording" if is_recording else "Start recording",
                        icon=(":material/stop_circle:" if is_recording else ":material/mic:"),
                        width="stretch",
                        key=f"recording_toggle_{current}",
                        disabled=(hold_capture_pending or timer_due)
                    )
                with hold_col:
                    hold_to_speak_button(
                        key=f"hold_to_speak_{current}",
                        disabled=(existing_recording is not None or timer_due),
                        force_stop=timer_due
                    )
                with submit_col:
                    submit_clicked = st.button(
                        "Submit answer for evaluation",
                        width="stretch",
                        type="primary",
                        icon=":material/auto_awesome:",
                        key=f"evaluate_answer_{current}",
                        disabled=(
                            is_recording
                            or hold_capture_pending
                            or timer_due
                            or bool(st.session_state.get("_evaluating_lock"))
                        )
                    )

                if recording_clicked:
                    if is_recording:
                        recording = st.session_state.get("active_recording")
                        try:
                            with st.spinner("Converting your speech to text..."):
                                transcription = stop_recording(recording)
                            st.session_state["active_recording"] = None
                            st.session_state.pop("active_recording_context", None)
                            if transcription and not transcription.startswith("ERROR:"):
                                st.session_state["pending_transcription"] = transcription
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
                            recording = start_recording()
                            if isinstance(recording, str) and recording.startswith("ERROR:"):
                                st.error(recording)
                            else:
                                st.session_state["active_recording"] = recording
                                st.session_state["active_recording_context"] = "interview"
                                st.rerun()
                        except Exception as error:
                            st.error(f"Recording error: {error}")

                if submit_clicked:
                    answer = st.session_state.get(answer_key, "").strip()
                    if not answer:
                        st.warning("Please enter or record your answer before submitting.")
                    else:
                        st.session_state["_evaluating_lock"] = True
                        try:
                            with st.spinner("AI is evaluating your response..."):
                                _evaluate_current_answer(question, answer, candidate, current)
                            st.session_state.pop("_evaluating_lock", None)
                            st.rerun()
                        except Exception as error:
                            st.session_state.pop("_evaluating_lock", None)
                            st.error(f"Evaluation failed: {error}")

        else:
            with st.container(border=True, key=f"submitted_answer_card_{current}"):
                st.markdown("#### :material/lock: Submitted answer")
                st.text_area(
                    "Your submitted response",
                    value=submitted_answer or "",
                    height=115,
                    disabled=True,
                    key=f"locked_answer_{current}",
                    label_visibility="collapsed"
                )

            evaluation_text = st.session_state["evaluations"].get(
                current,
                "Evaluation is not available."
            )
            parsed_score = extract_score(evaluation_text)
            with st.container(border=True, key=f"evaluation_card_{current}"):
                eval_head_col, eval_score_col = st.columns([3, 1], vertical_alignment="center")
                eval_head_col.markdown("#### :material/auto_awesome: AI evaluation")
                if parsed_score is not None:
                    eval_score_col.badge(
                        f"Score: {parsed_score:.1f}/10" if not parsed_score.is_integer() else f"Score: {int(parsed_score)}/10",
                        icon=":material/grade:",
                        color="blue"
                    )
                st.markdown(evaluation_text)

            if current < total_questions - 1:
                if st.button(
                    "Continue to next question",
                    width="stretch",
                    type="primary",
                    icon=":material/arrow_forward:",
                    key=f"next_question_{current}"
                ):
                    next_index = current + 1
                    destination = _question_page(next_index)
                    if destination is None:
                        st.error("The next question page is not available. Please return to interview setup.")
                    else:
                        st.session_state["current_question"] = next_index
                        st.session_state["show_evaluation"] = False
                        st.session_state["auto_read_question"] = next_index
                        st.session_state["question_audio_index"] = None
                        st.session_state["question_playback_id"] = None
                        st.session_state["question_audio_ends_at"] = None
                        st.session_state["question_timer_index"] = None
                        st.session_state["question_timer_elapsed"] = 0.0
                        st.session_state["question_timer_started_at"] = None
                        st.session_state["timer_expiry_requested"] = None
                        st.session_state["timer_expiry_handled"] = None
                        st.session_state["active_recording"] = None
                        st.session_state["scroll_to_question"] = next_index
                        persist_interview_progress()
                        st.switch_page(destination)
            else:
                if st.button(
                    "Finish interview and view results",
                    width="stretch",
                    type="primary",
                    icon=":material/emoji_events:",
                    key="finish_interview"
                ):
                    if not st.session_state.get("interview_session_completed", False):
                        from database import complete_interview_session

                        session_id = st.session_state.get("interview_session_id")
                        if session_id is not None:
                            complete_interview_session(session_id)
                        st.session_state["interview_session_completed"] = True
                    persist_interview_progress()
                st.switch_page("pages/4_Results.py")
