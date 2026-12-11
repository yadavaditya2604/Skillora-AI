import json
from datetime import date

import streamlit as st

from auth import get_user_from_login_session, revoke_login_session
from database import create_database, save_contact_message
from question_page_registry import get_question_page
from skillora_styles import SKILLORA_GLOBAL_CSS


_AUTH_COOKIE_NAME = "skillora_login"
_LOGIN_SESSION_SECONDS = 30 * 24 * 60 * 60


def render_html(content):
    if hasattr(st, "html"):
        st.html(content)
    else:
        st.markdown(content, unsafe_allow_html=True)


def _write_auth_cookie(token=None):
    cookie_name_json = json.dumps(_AUTH_COOKIE_NAME)
    if token:
        token_literal = json.dumps(token)
        js_body = f"""
        (() => {{
            const name = {cookie_name_json};
            const val = {token_literal};
            const isHttps = window.location.protocol === "https:";
            const inFrame = (() => {{ try {{ return window.self !== window.top; }} catch (_) {{ return true; }} }})();
            const attrs = isHttps
                ? (inFrame ? "; SameSite=None; Secure; Partitioned" : "; SameSite=Lax; Secure")
                : "; SameSite=Lax";
            document.cookie = name + "=" + encodeURIComponent(val) + "; Path=/; Max-Age=2592000" + attrs;
        }})();
        """
    else:
        js_body = f"""
        (() => {{
            const name = {cookie_name_json};
            const isHttps = window.location.protocol === "https:";
            const inFrame = (() => {{ try {{ return window.self !== window.top; }} catch (_) {{ return true; }} }})();
            const attrs = isHttps
                ? (inFrame ? "; SameSite=None; Secure; Partitioned" : "; SameSite=Lax; Secure")
                : "; SameSite=Lax";
            document.cookie = name + "=; Path=/; Max-Age=0" + attrs;
        }})();
        """

    st.html(f"<script>{js_body}</script>", unsafe_allow_javascript=True)


def _read_auth_cookie():
    try:
        cookies = getattr(st.context, "cookies", None)
        if not cookies:
            return None
        raw = cookies.get(_AUTH_COOKIE_NAME)
        if not raw or not isinstance(raw, str):
            return None
        from urllib.parse import unquote
        cleaned = unquote(raw).strip()
        return cleaned or None
    except Exception:
        return None


def _restore_login():
    if st.session_state.pop("_clear_login_cookie", False):
        _write_auth_cookie()
        return

    pending_token = st.session_state.pop("_pending_login_cookie", None)
    cookie_token = _read_auth_cookie()

    active_token = st.session_state.get("auth_session_token")
    if active_token:
        if pending_token or cookie_token != active_token:
            _write_auth_cookie(pending_token or active_token)
        user = get_user_from_login_session(active_token)
        if user:
            st.session_state["user"] = user
            return
        st.session_state.pop("user", None)
        st.session_state.pop("auth_session_token", None)
        _write_auth_cookie()
        return

    if st.session_state.get("user"):
        st.session_state.pop("user", None)

    candidate_cookie = pending_token or cookie_token
    if not candidate_cookie:
        return

    if pending_token:
        _write_auth_cookie(pending_token)

    user = get_user_from_login_session(candidate_cookie)
    if user:
        st.session_state["user"] = user
        st.session_state["auth_session_token"] = candidate_cookie
        if cookie_token != candidate_cookie:
            _write_auth_cookie(candidate_cookie)
    else:
        _write_auth_cookie()


def setup_page():
    st.set_page_config(
        page_title="Skillora AI",
        page_icon="assets/skillora-favicon.svg",
        layout="wide",
        initial_sidebar_state="collapsed"
    )

    create_database()
    _restore_login()

    st.html(SKILLORA_GLOBAL_CSS)


def sign_out():
    token = (
        st.session_state.get("auth_session_token")
        or st.context.cookies.get(_AUTH_COOKIE_NAME)
    )
    revoke_login_session(token)
    st.session_state.clear()
    st.session_state["_clear_login_cookie"] = True
    st.rerun()


def _get_interview_entry_page():
    if st.session_state.get("interview_session_completed", False):
        return "pages/2_Interview_Setup.py"
    if (
        st.session_state.get("interview_questions")
        and not st.session_state.get("practice_completed", False)
    ):
        return "pages/10_Practice_Question.py"
    return get_question_page(
        st.session_state.get("current_question", 0)
    ) or "pages/3_Interview_Test.py"


def _stop_active_interview_media():
    """Stop active browser/server TTS playback and active microphone recording."""
    active_q_audio = st.session_state.get("question_audio_index")
    if active_q_audio is not None:
        stop_key = f"speech_stop_nonce_{active_q_audio}"
        st.session_state[stop_key] = int(st.session_state.get(stop_key, 0)) + 1
        try:
            from voice_handler import stop_speaking

            stop_speaking()
        except Exception:
            pass
        st.session_state["question_audio_index"] = None
        st.session_state["question_playback_id"] = None
        st.session_state["question_audio_ends_at"] = None

    captured_text = ""
    active_recording = st.session_state.get("active_recording")
    if active_recording is not None:
        try:
            from voice_handler import stop_recording

            transcription = stop_recording(active_recording)
            if transcription and not transcription.startswith("ERROR:"):
                captured_text = transcription.strip()
                context = st.session_state.get("active_recording_context")
                pending_key = (
                    "practice_pending_transcription"
                    if context == "practice"
                    else "pending_transcription"
                )
                st.session_state[pending_key] = captured_text
        except Exception:
            pass
        st.session_state["active_recording"] = None
        st.session_state.pop("active_recording_context", None)

    return captured_text


def finish_active_interview(
    *,
    current_index=None,
    current_question="",
    answer_key=None,
    evaluate_draft=True,
):
    """Stop media, pause timer, optionally evaluate an unsubmitted draft, and finish."""
    from database import complete_interview_session, save_interview_result
    from interview_agent import evaluate_answer, is_ai_error
    from interview_state import pause_question_timer, persist_interview_progress

    captured_text = _stop_active_interview_media()
    pause_question_timer()
    st.session_state["question_timer_started_at"] = None

    if answer_key and captured_text:
        existing = (st.session_state.get(answer_key) or "").rstrip()
        st.session_state[answer_key] = (
            f"{existing}\n{captured_text}" if existing else captured_text
        )
        st.session_state.pop("pending_transcription", None)

    st.session_state.setdefault("answers", {})
    st.session_state.setdefault("evaluations", {})

    candidate = st.session_state.get("candidate") or {}
    if (
        evaluate_draft
        and current_index is not None
        and current_index not in st.session_state["answers"]
        and answer_key
    ):
        draft = (st.session_state.get(answer_key) or "").strip()
        if draft and current_question:
            with st.spinner("Evaluating your current response before finishing..."):
                evaluation = evaluate_answer(
                    current_question,
                    draft,
                    candidate.get("role", ""),
                    candidate.get("experience", ""),
                    profession_category=candidate.get("profession_category"),
                )
            if is_ai_error(evaluation):
                return evaluation
            st.session_state["answers"][current_index] = draft
            st.session_state["evaluations"][current_index] = evaluation
            save_interview_result(
                candidate.get("email", ""),
                current_question,
                draft,
                evaluation,
                st.session_state.get("interview_session_id"),
            )

    session_id = st.session_state.get("interview_session_id")
    if session_id is not None:
        complete_interview_session(session_id)

    st.session_state["interview_session_completed"] = True
    st.session_state["final_interview_analysis"] = ""
    st.session_state.pop("_final_interview_analysis_attempted", None)
    st.session_state.pop("final_interview_analysis_error", None)
    persist_interview_progress()
    return None


def render_interview_exit_button(
    key,
    *,
    show_finish=False,
    current_index=None,
    current_question="",
    answer_key=None,
    answered_count=0,
    total_questions=0,
):
    """Render distinct Exit Interview (save & pause) and optional Finish Interview controls."""
    confirm_key = f"confirm_finish_{key}"
    draft_error_key = f"finish_draft_error_{key}"

    with st.container(horizontal=True, vertical_alignment="center", gap="small"):
        st.space("stretch")
        exit_clicked = st.button(
            "Exit interview",
            icon=":material/logout:",
            type="secondary",
            help="Save your progress, pause the timer, and return to the dashboard to continue later.",
            key=f"exit_interview_{key}"
        )
        finish_clicked = False
        if show_finish:
            finish_clicked = st.button(
                "Finish interview",
                icon=":material/flag:",
                type="secondary",
                help="End the interview now and view your final evaluation for answered questions.",
                key=f"finish_interview_early_{key}"
            )

    if exit_clicked:
        from dashboard_page import dashboard_page
        from interview_state import pause_question_timer, persist_interview_progress

        _stop_active_interview_media()
        pause_question_timer()
        st.session_state.pop(confirm_key, None)
        st.session_state.pop(draft_error_key, None)
        persist_interview_progress()
        st.switch_page(dashboard_page)

    if finish_clicked:
        st.session_state[confirm_key] = True
        st.session_state.pop(draft_error_key, None)

    if show_finish and st.session_state.get(confirm_key):
        unanswered = max(0, int(total_questions) - int(answered_count))
        with st.container(border=True, key=f"finish_confirm_card_{key}"):
            st.warning(
                f"Finish this interview now? You have **{answered_count} of {total_questions}** "
                f"submitted answers ({unanswered} remaining). Unanswered questions will be skipped "
                "and you will go directly to your final AI evaluation."
            )
            draft_err = st.session_state.get(draft_error_key)
            if draft_err:
                st.error(draft_err)

            confirm_col, skip_draft_col, cancel_col = st.columns(
                [1.4, 1.4, 1] if draft_err else [1.5, 0.01, 1],
                gap="small"
            )
            if confirm_col.button(
                "Yes, finish interview",
                type="primary",
                icon=":material/check_circle:",
                width="stretch",
                key=f"confirm_finish_yes_{key}"
            ):
                err = finish_active_interview(
                    current_index=current_index,
                    current_question=current_question,
                    answer_key=answer_key,
                    evaluate_draft=True,
                )
                if err:
                    st.session_state[draft_error_key] = err
                    st.rerun()
                st.session_state.pop(confirm_key, None)
                st.session_state.pop(draft_error_key, None)
                st.switch_page("pages/4_Results.py")

            if draft_err and skip_draft_col.button(
                "Finish without draft",
                type="secondary",
                width="stretch",
                key=f"confirm_finish_skip_draft_{key}"
            ):
                finish_active_interview(
                    current_index=current_index,
                    current_question=current_question,
                    answer_key=answer_key,
                    evaluate_draft=False,
                )
                st.session_state.pop(confirm_key, None)
                st.session_state.pop(draft_error_key, None)
                st.switch_page("pages/4_Results.py")

            if cancel_col.button(
                "Keep practicing",
                type="secondary",
                width="stretch",
                key=f"confirm_finish_cancel_{key}"
            ):
                st.session_state.pop(confirm_key, None)
                st.session_state.pop(draft_error_key, None)
                st.rerun()


def _nav_link(page, label, icon, *, nav_id, active=False):
    container_key = (
        f"skillora_nav_active_{nav_id}"
        if active
        else f"skillora_nav_item_{nav_id}"
    )
    with st.container(width="content", key=container_key):
        st.page_link(page, label=label, icon=icon)


def render_top_nav(dashboard_page, current_path=""):
    user = st.session_state.get("user")
    normalized = (current_path or "").strip("/").casefold()
    with st.container(
        horizontal=True,
        vertical_alignment="center",
        gap="small",
        border=False,
        key="skillora_nav"
    ):
        with st.container(
            horizontal=True,
            vertical_alignment="center",
            gap="small",
            width="content",
            key="skillora_brand"
        ):
            st.image(
                "assets/skillora-mark.svg",
                width=38,
                alt="Skillora AI logo"
            )
            st.markdown("**Skillora** :blue-badge[AI]")
        if user:
            _nav_link(
                dashboard_page,
                "Dashboard",
                ":material/dashboard:",
                nav_id="dashboard",
                active=normalized in ("", "dashboard")
            )
            _nav_link(
                "pages/1_Candidate_Registration.py",
                "Profile",
                ":material/person:",
                nav_id="profile",
                active=normalized in ("candidate_registration", "1_candidate_registration")
            )
            _nav_link(
                "pages/2_Interview_Setup.py",
                "Interview Setup",
                ":material/tune:",
                nav_id="setup",
                active=normalized in ("interview_setup", "2_interview_setup")
            )
            _nav_link(
                _get_interview_entry_page(),
                "Interview",
                ":material/record_voice_over:",
                nav_id="interview",
                active=(
                    normalized in ("interview", "interview_test", "3_interview_test", "practice-question")
                    or normalized.startswith("interview-question-")
                )
            )
            _nav_link(
                "pages/4_Results.py",
                "Results",
                ":material/emoji_events:",
                nav_id="results",
                active=normalized in ("results", "4_results")
            )
            _nav_link(
                "pages/5_Interview_History.py",
                "Interview History",
                ":material/history:",
                nav_id="history",
                active=normalized in ("interview_history", "5_interview_history")
            )
            st.space("stretch")
            if st.button(
                "Sign out",
                icon=":material/logout:",
                key="top_nav_signout"
            ):
                sign_out()
        else:
            _nav_link(
                "pages/0_Home.py",
                "Home",
                ":material/home:",
                nav_id="home",
                active=normalized in ("", "home", "0_home")
            )
            if normalized in ("", "home", "0_home"):
                st.markdown(
                    '<a class="skillora-nav-anchor" href="#how-it-works">How it works</a>'
                    '<a class="skillora-nav-anchor" href="#key-features">Features</a>'
                    '<a class="skillora-nav-anchor" href="#professions">Professions</a>',
                    unsafe_allow_html=True
                )
            st.space("stretch")
            _nav_link(
                "pages/0_Login.py",
                "Log in",
                ":material/login:",
                nav_id="login",
                active=normalized in ("login", "0_login")
            )
            if st.button(
                "Start Interview",
                type="primary",
                icon=":material/arrow_forward:",
                key="top_nav_signup"
            ):
                st.switch_page("pages/0_Signup.py")
    st.html('<div class="skillora-nav-spacer"></div>')


def render_support_chatbot():
    """Render a small Gemini-powered help chat without accessing account data."""
    is_open = bool(st.session_state.get("skillora_support_chat_open", False))

    with st.container(key="skillora_chatbot"):
        if is_open:
            with st.container(border=True, key="skillora_chat_panel"):
                st.markdown("### Skillora Support")
                st.caption(
                    "Ask about registration, interview setup, timers, voice, "
                    "feedback, results, or history."
                )
                st.caption("Don't share passwords or private account details in chat.")

                messages = st.session_state.setdefault(
                    "skillora_support_chat_messages",
                    [{
                        "role": "assistant",
                        "content": "Hi! How can I help you use Skillora AI?"
                    }]
                )
                for message in messages[-10:]:
                    with st.chat_message(message["role"]):
                        st.write(message["content"])

                with st.form(
                    "skillora_support_chat_form",
                    clear_on_submit=True
                ):
                    prompt = st.text_input(
                        "Your question",
                        placeholder="How do I start an interview?",
                        max_chars=800,
                        key="skillora_support_chat_input"
                    )
                    submitted = st.form_submit_button(
                        "Send",
                        type="primary",
                        icon=":material/send:",
                        width="stretch"
                    )

                if submitted:
                    if not prompt.strip():
                        st.warning("Type a question first.")
                    else:
                        messages.append({"role": "user", "content": prompt.strip()})
                        from interview_agent import generate_support_reply

                        with st.spinner("Preparing a reply..."):
                            reply = generate_support_reply(messages[-10:])
                        messages.append({"role": "assistant", "content": reply})
                        st.session_state["skillora_support_chat_messages"] = messages[-20:]
                        st.rerun()

        if st.button(
            "Close chat" if is_open else "Chat with Skillora",
            type="primary",
            icon=":material/close:" if is_open else ":material/support_agent:",
            help="Close chat" if is_open else "Chat with Skillora",
            width="content",
            key="skillora_support_chat_toggle"
        ):
            st.session_state["skillora_support_chat_open"] = not is_open
            st.rerun()


def render_footer(dashboard_page, *, authenticated):
    user = st.session_state.get("user") or {}

    with st.container(key="skillora_footer"):
        brand_col, links_col, features_col, connect_col = st.columns(
            [1.3, 1, 1.15, 1.25],
            gap="large",
            vertical_alignment="top"
        )

        with brand_col:
            st.image(
                "assets/skillora-logo-horizontal.svg",
                width=192,
                alt="Skillora AI logo"
            )
            st.caption(
                "AI-powered interview practice built to help students and "
                "professionals prepare across technical and non-technical careers."
            )
            st.caption("Voice · Resume & Resume-Free · Instant Coaching")

        with links_col:
            st.markdown("**Navigation**")
            if authenticated:
                st.page_link(
                    dashboard_page,
                    label="Dashboard",
                    icon=":material/dashboard:"
                )
                st.page_link(
                    "pages/1_Candidate_Registration.py",
                    label="Candidate profile",
                    icon=":material/person:"
                )
                st.page_link(
                    "pages/2_Interview_Setup.py",
                    label="Interview setup",
                    icon=":material/tune:"
                )
                st.page_link(
                    _get_interview_entry_page(),
                    label="Interview",
                    icon=":material/record_voice_over:"
                )
                st.page_link(
                    "pages/4_Results.py",
                    label="Results & PDF",
                    icon=":material/emoji_events:"
                )
                st.page_link(
                    "pages/5_Interview_History.py",
                    label="Saved & history",
                    icon=":material/history:"
                )
            else:
                st.page_link(
                    "pages/0_Home.py",
                    label="Home",
                    icon=":material/home:"
                )
                st.page_link(
                    "pages/0_Login.py",
                    label="Log in",
                    icon=":material/login:"
                )
                st.page_link(
                    "pages/0_Signup.py",
                    label="Start interview (Sign up)",
                    icon=":material/person_add:"
                )

        with features_col:
            st.markdown("**Platform & Professions**")
            st.caption("• With Resume or Without Resume")
            st.caption("• Piper Voice Reading & Hold to Speak")
            st.caption("• Timed Practice, Exit & Early Finish")
            st.caption("• Overall AI Coaching & PDF Reports")
            st.space("small")
            st.markdown("**Categories**")
            st.caption(
                "Technology · Business · Sales & Marketing · HR · Finance · "
                "Design · Education & Operations"
            )

        with connect_col:
            st.markdown("**Legal**")
            st.page_link(
                "pages/6_Privacy_Policy.py",
                label="Privacy Policy",
                icon=":material/lock:"
            )
            st.page_link(
                "pages/8_Terms_of_Service.py",
                label="Terms & Conditions",
                icon=":material/description:"
            )
            st.page_link(
                "pages/11_Cookie_Policy.py",
                label="Cookie Policy",
                icon=":material/cookie:"
            )
            st.page_link(
                "pages/7_Cookie_Settings.py",
                label="Cookie Settings",
                icon=":material/tune:"
            )
            st.page_link(
                "pages/9_Data_Deletion.py",
                label="Data Rights",
                icon=":material/shield_person:"
            )
            st.space("small")
            st.markdown("**Support**")
            st.page_link(
                "pages/12_Help_Support.py",
                label="Help & Support",
                icon=":material/help:"
            )
            st.page_link(
                "pages/13_Legal_Policies.py",
                label="Legal & Policies",
                icon=":material/gavel:"
            )
            st.caption("Email: `support@skillora.example`")
            with st.popover(
                "Contact us",
                icon=":material/mail:",
                help="Send a message to the Skillora AI team"
            ):
                with st.form("skillora_contact_form"):
                    name = st.text_input(
                        "Your name",
                        value=user.get("name", ""),
                        key="contact_name"
                    )
                    email = st.text_input(
                        "Email address",
                        value=user.get("email", ""),
                        key="contact_email"
                    )
                    message = st.text_area(
                        "Message",
                        max_chars=2000,
                        height=120,
                        key="contact_message"
                    )
                    submitted = st.form_submit_button(
                        "Send message",
                        type="primary",
                        width="stretch"
                    )

                if submitted:
                    if not name.strip() or not email.strip() or not message.strip():
                        st.error("Please complete all fields before sending.")
                    elif "@" not in email or "." not in email.rsplit("@", 1)[-1]:
                        st.error("Please enter a valid email address.")
                    else:
                        try:
                            save_contact_message(name, email, message)
                            st.success("Thanks — your message has been received.")
                        except Exception as error:
                            st.error(f"Could not send your message: {error}")

            st.markdown("**Follow Skillora**")
            social_links = (
                ("Instagram", "https://www.instagram.com/", "assets/instagram.svg"),
                ("LinkedIn", "https://www.linkedin.com/", "assets/linkedin.svg"),
                ("YouTube", "https://www.youtube.com/", "assets/youtube.svg"),
                ("GitHub", "https://github.com/", "assets/github.svg"),
            )
            for label, url, logo_path in social_links:
                with st.container(
                    horizontal=True,
                    vertical_alignment="center",
                    gap="small"
                ):
                    st.image(
                        logo_path,
                        width=24,
                        alt=f"{label} logo"
                    )
                    st.markdown(
                        f'<a class="skillora-social-link" href="{url}" '
                        'target="_blank" rel="noopener noreferrer">'
                        f'{label}</a>',
                        unsafe_allow_html=True
                    )

        st.divider()
        st.caption(f"© {date.today().year} Skillora AI. All rights reserved.")
