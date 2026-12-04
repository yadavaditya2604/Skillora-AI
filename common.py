import json
from datetime import date

import streamlit as st

from auth import get_user_from_login_session, revoke_login_session
from database import create_database, save_contact_message
from question_page_registry import get_question_page


_AUTH_COOKIE_NAME = "skillora_login"
_LOGIN_SESSION_SECONDS = 30 * 24 * 60 * 60


def render_html(content):
    if hasattr(st, "html"):
        st.html(content)
    else:
        st.markdown(content, unsafe_allow_html=True)


def _write_auth_cookie(token=None):
    if token:
        token_literal = json.dumps(token)
        cookie_action = (
            f"document.cookie = {_AUTH_COOKIE_NAME!r} + '=' + {token_literal} + "
            "'; Path=/; Max-Age=2592000; SameSite=Lax' + secure;"
        )
    else:
        cookie_action = (
            f"document.cookie = {_AUTH_COOKIE_NAME!r} + "
            "'=; Path=/; Max-Age=0; SameSite=Lax' + secure;"
        )

    st.html(
        f"""<script>
        const secure = window.location.protocol === "https:" ? "; Secure" : "";
        {cookie_action}
        </script>""",
        unsafe_allow_javascript=True
    )


def _restore_login():
    if st.session_state.pop("_clear_login_cookie", False):
        _write_auth_cookie()
        return

    pending_token = st.session_state.pop("_pending_login_cookie", None)
    if pending_token:
        _write_auth_cookie(pending_token)

    active_token = st.session_state.get("auth_session_token")
    if active_token:
        user = get_user_from_login_session(active_token)
        if user:
            st.session_state["user"] = user
            return
        st.session_state.pop("user", None)
        st.session_state.pop("auth_session_token", None)

    if st.session_state.get("user"):
        st.session_state.pop("user", None)

    cookie_token = st.context.cookies.get(_AUTH_COOKIE_NAME)
    if not cookie_token:
        return

    user = get_user_from_login_session(cookie_token)
    if user:
        st.session_state["user"] = user
        st.session_state["auth_session_token"] = cookie_token
    else:
        _write_auth_cookie()


def setup_page():
    st.set_page_config(
        page_title="Skillora AI",
        page_icon="assets/skillora-mark.svg",
        layout="wide",
        initial_sidebar_state="collapsed"
    )

    create_database()
    _restore_login()

    st.html("""
    <style>
    .st-key-skillora_nav {
        position: fixed;
        top: 4.5rem;
        left: 0;
        right: 0;
        translate: 0 0;
        width: auto;
        max-width: none;
        box-sizing: border-box;
        z-index: 1000;
        padding: 0.35rem clamp(0.75rem, 2.5vw, 2rem);
        background: rgba(11, 16, 32, 0.96);
        backdrop-filter: blur(12px);
        box-shadow: 0 10px 28px rgba(2, 8, 23, 0.24);
    }

    .st-key-skillora_footer {
        margin: 3.5rem auto 1.25rem;
        padding: 1.5rem 1.5rem 1rem;
        background: linear-gradient(135deg, #0E172B, #111F38);
        border: 1px solid #263B5B;
        border-radius: 18px;
        box-shadow: 0 14px 34px rgba(2, 8, 23, .18);
    }

    .st-key-skillora_chatbot {
        position: fixed !important;
        right: 1.25rem;
        bottom: 1.1rem;
        z-index: 1200;
        width: min(24rem, calc(100vw - 2rem));
        display: flex;
        flex-direction: column;
        align-items: flex-end;
    }

    .st-key-skillora_chat_panel {
        width: 100%;
        max-height: min(68vh, 36rem);
        overflow-y: auto;
        background: linear-gradient(145deg, #101A2E, #14223B);
        border: 1px solid #344B6B;
        box-shadow: 0 18px 48px rgba(0, 0, 0, .42);
    }

    .st-key-skillora_chatbot button {
        box-shadow: 0 8px 24px rgba(37, 99, 235, .28);
    }

    .st-key-skillora_support_chat_toggle {
        width: fit-content;
        align-self: flex-end;
    }

    .st-key-skillora_support_chat_toggle button {
        width: 3.4rem;
        height: 3.4rem;
        min-height: 3.4rem;
        padding: 0 !important;
        border-radius: 50% !important;
        justify-content: center;
    }

    .st-key-skillora_support_chat_toggle button p {
        position: absolute;
        width: 1px;
        height: 1px;
        padding: 0;
        margin: -1px;
        overflow: hidden;
        clip: rect(0, 0, 0, 0);
        white-space: nowrap;
        border: 0;
    }

    .st-key-skillora_support_chat_toggle button [data-testid="stIconMaterial"] {
        font-size: 1.5rem !important;
    }

    @media (max-width: 640px) {
        .st-key-skillora_chatbot {
            right: .65rem;
            bottom: .65rem;
            width: calc(100vw - 1.3rem);
        }
    }

    .st-key-skillora_footer p {
        margin-bottom: .35rem;
    }

    .st-key-skillora_footer a {
        color: #93C5FD !important;
    }

    .st-key-skillora_footer .skillora-social-link {
        display: inline-block;
        color: #C7D7EE !important;
        font-weight: 600;
        text-decoration: none !important;
        transition: color 160ms ease, transform 160ms ease;
    }

    .st-key-skillora_footer .skillora-social-link:hover {
        color: #FFFFFF !important;
        transform: translateX(3px);
    }

    @media (prefers-reduced-motion: reduce) {
        .st-key-skillora_footer .skillora-social-link { transition: none; }
    }

    .st-key-skillora_footer [data-testid="stCaptionContainer"] {
        color: #9FB1CA;
    }

    .st-key-skillora_brand p {
        font-size: 1.08rem;
        margin: 0;
    }

    @keyframes skillora-rise-in {
        from { opacity: 0; transform: translateY(12px); }
        to { opacity: 1; transform: translateY(0); }
    }
    @media (prefers-reduced-motion: no-preference) {
        .st-key-skillora_nav,
        .st-key-home_hero,
        .st-key-home_preview,
        .st-key-home_registration_count,
        .st-key-home_step_profile,
        .st-key-home_step_practice,
        .st-key-home_step_feedback,
        .st-key-home_cta,
        .st-key-dashboard_hero,
        .st-key-dashboard_action_profile,
        .st-key-dashboard_action_setup,
        .st-key-dashboard_action_practice,
        .st-key-dashboard_action_results,
        .st-key-login_intro,
        .st-key-login_form_card,
        .st-key-signup_intro,
        .st-key-signup_form_card,
        .st-key-candidate_intro,
        .st-key-interview_setup_intro,
        .st-key-interview_question_card,
        .st-key-results_summary,
        .st-key-history_session_1,
        .st-key-history_session_2,
        .st-key-history_session_3,
        .st-key-history_session_4,
        .st-key-history_session_5,
        .st-key-history_session_6,
        .st-key-history_session_7,
        .st-key-history_session_8,
        .st-key-history_session_9,
        .st-key-history_session_10 {
            animation: skillora-rise-in 480ms cubic-bezier(.2,.75,.25,1) both;
        }

        .st-key-skillora_nav,
        .st-key-home_preview,
        .st-key-home_registration_count,
        .st-key-home_step_profile,
        .st-key-home_step_practice,
        .st-key-home_step_feedback,
        .st-key-home_cta,
        .st-key-dashboard_hero,
        .st-key-dashboard_action_profile,
        .st-key-dashboard_action_setup,
        .st-key-dashboard_action_practice,
        .st-key-dashboard_action_results,
        .st-key-login_form_card,
        .st-key-signup_form_card,
        .st-key-candidate_intro,
        .st-key-interview_setup_intro,
        .st-key-interview_question_card,
        .st-key-results_summary,
        .st-key-history_session_1,
        .st-key-history_session_2,
        .st-key-history_session_3,
        .st-key-history_session_4,
        .st-key-history_session_5,
        .st-key-history_session_6,
        .st-key-history_session_7,
        .st-key-history_session_8,
        .st-key-history_session_9,
        .st-key-history_session_10 {
            transition: transform 190ms ease, box-shadow 190ms ease, outline-color 190ms ease;
        }

        .st-key-home_preview:hover,
        .st-key-home_registration_count:hover,
        .st-key-home_step_profile:hover,
        .st-key-home_step_practice:hover,
        .st-key-home_step_feedback:hover,
        .st-key-home_cta:hover,
        .st-key-dashboard_action_profile:hover,
        .st-key-dashboard_action_setup:hover,
        .st-key-dashboard_action_practice:hover,
        .st-key-dashboard_action_results:hover,
        .st-key-dashboard_hero:hover,
        .st-key-login_intro:hover,
        .st-key-login_form_card:hover,
        .st-key-signup_intro:hover,
        .st-key-signup_form_card:hover,
        .st-key-candidate_intro:hover,
        .st-key-interview_setup_intro:hover,
        .st-key-interview_question_card:hover,
        .st-key-results_summary:hover,
        .st-key-history_session_1:hover,
        .st-key-history_session_2:hover,
        .st-key-history_session_3:hover,
        .st-key-history_session_4:hover,
        .st-key-history_session_5:hover,
        .st-key-history_session_6:hover,
        .st-key-history_session_7:hover,
        .st-key-history_session_8:hover,
        .st-key-history_session_9:hover,
        .st-key-history_session_10:hover {
            transform: translateY(-4px);
            outline: 1px solid rgba(96, 165, 250, .42);
            box-shadow: 0 16px 36px rgba(18, 39, 82, .35);
        }

        .st-key-skillora_brand img {
            transition: transform 180ms ease, filter 180ms ease;
        }
        .st-key-skillora_brand:hover img {
            transform: rotate(-5deg) scale(1.06);
            filter: drop-shadow(0 4px 9px rgba(59, 130, 246, .42));
        }

        .st-key-skillora_nav button,
        .st-key-skillora_nav a,
        .st-key-home_hero button,
        .st-key-home_hero a,
        .st-key-home_cta button,
        .st-key-login_form_card button,
        .st-key-signup_form_card button,
        .st-key-dashboard_action_profile button,
        .st-key-dashboard_action_setup button,
        .st-key-dashboard_action_practice button,
        .st-key-dashboard_action_results button,
        button,
        a {
            transition: transform 170ms ease, box-shadow 170ms ease;
        }

        .st-key-skillora_nav button:hover,
        .st-key-skillora_nav a:hover,
        .st-key-home_hero button:hover,
        .st-key-home_hero a:hover,
        .st-key-home_cta button:hover,
        .st-key-login_form_card button:hover,
        .st-key-signup_form_card button:hover,
        .st-key-dashboard_action_profile button:hover,
        .st-key-dashboard_action_setup button:hover,
        .st-key-dashboard_action_practice button:hover,
        .st-key-dashboard_action_results button:hover,
        button:hover,
        a:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 20px rgba(59, 130, 246, .28);
        }

        /* Keep app actions distinct from the navy page and card surfaces. */
        main button:not([aria-haspopup]):not([role="tab"]):not([aria-label="Show password"]):not([aria-label^="Help for"]) {
            background: linear-gradient(135deg, #2459A6, #3479D9) !important;
            border: 1px solid #5B91DF !important;
            color: #F8FAFC !important;
            box-shadow: 0 4px 14px rgba(37, 99, 235, .2);
        }

        main [class*="st-key-recording_toggle_"] button {
            box-sizing: border-box !important;
            height: 48px !important;
            min-height: 48px !important;
            padding: 10px 14px !important;
            border-radius: 12px !important;
            font-size: 14px !important;
            font-weight: 600 !important;
            line-height: 1.2 !important;
        }

        main button:not([aria-haspopup]):not([role="tab"]):not([aria-label="Show password"]):not([aria-label^="Help for"]):hover {
            background: linear-gradient(135deg, #2D69BD, #4B8DF0) !important;
            border-color: #91B9F2 !important;
            box-shadow: 0 8px 22px rgba(59, 130, 246, .34) !important;
        }

        main button:focus-visible {
            outline: 3px solid rgba(96, 165, 250, .58) !important;
            outline-offset: 2px;
        }

        main button[aria-label="Show password"] {
            background: transparent !important;
            border: 0 !important;
            box-shadow: none !important;
            color: #B8CCE5 !important;
            transform: none !important;
        }

        main button[aria-label="Show password"]:hover {
            background: #294566 !important;
            box-shadow: none !important;
        }

        main button[aria-label^="Help for"] {
            background: transparent !important;
            border: 0 !important;
            box-shadow: none !important;
            color: #A8BDD8 !important;
            transform: none !important;
        }

        main button[aria-label^="Help for"]:hover {
            background: #294566 !important;
            box-shadow: none !important;
        }

        main input[type="text"],
        main input[type="email"],
        main input[type="password"],
        main input[type="number"],
        main input[type="search"],
        main textarea {
            background-color: #172943 !important;
            border: 1px solid #426188 !important;
            border-radius: 12px !important;
            color: #F4F8FF !important;
            caret-color: #93C5FD;
            transition: background-color 160ms ease, border-color 160ms ease,
                box-shadow 160ms ease;
        }

        main input[type="text"]::placeholder,
        main input[type="email"]::placeholder,
        main input[type="password"]::placeholder,
        main input[type="number"]::placeholder,
        main input[type="search"]::placeholder,
        main textarea::placeholder {
            color: #A8BDD8 !important;
            opacity: 1;
        }

        main input[type="text"]:focus,
        main input[type="email"]:focus,
        main input[type="password"]:focus,
        main input[type="number"]:focus,
        main input[type="search"]:focus,
        main textarea:focus {
            background-color: #1B3150 !important;
            border-color: #75ACF5 !important;
            box-shadow: 0 0 0 3px rgba(59, 130, 246, .2) !important;
        }
    }

    @media (prefers-reduced-motion: reduce) {
        .st-key-skillora_brand img { transition: none; }
    }
    </style>
    """)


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
    if (
        st.session_state.get("interview_questions")
        and not st.session_state.get("practice_completed", False)
    ):
        return "pages/10_Practice_Question.py"
    return get_question_page(
        st.session_state.get("current_question", 0)
    ) or "pages/3_Interview_Test.py"


def render_top_nav(dashboard_page):
    user = st.session_state.get("user")
    with st.container(
        horizontal=True,
        vertical_alignment="center",
        gap="small",
        border=True,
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
                width=42,
                alt="Skillora AI conversation and sparkle logo"
            )
            st.markdown("**Skillora** :blue-badge[AI]")
        if user:
            st.page_link(
                dashboard_page,
                label="Dashboard",
                icon=":material/dashboard:"
            )
            st.page_link(
                "pages/1_Candidate_Registration.py",
                label="Profile",
                icon=":material/person:"
            )
            st.page_link(
                "pages/2_Interview_Setup.py",
                label="Setup",
                icon=":material/tune:"
            )
            st.page_link(
                _get_interview_entry_page(),
                label="Interview",
                icon=":material/record_voice_over:"
            )
            st.page_link(
                "pages/4_Results.py",
                label="Results",
                icon=":material/emoji_events:"
            )
            st.page_link(
                "pages/5_Interview_History.py",
                label="History",
                icon=":material/history:"
            )
            st.space("stretch")
            if st.button(
                "Sign out",
                icon=":material/logout:",
                key="top_nav_signout"
            ):
                sign_out()
        else:
            st.page_link(
                "pages/0_Home.py",
                label="Home",
                icon=":material/home:"
            )
            st.space("stretch")
            st.page_link(
                "pages/0_Login.py",
                label="Log in",
                icon=":material/login:"
            )
            if st.button(
                "Create account",
                type="primary",
                icon=":material/arrow_forward:",
                key="top_nav_signup"
            ):
                st.switch_page("pages/0_Signup.py")
    st.space(64)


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
        brand_col, links_col, resources_col, connect_col = st.columns(
            [1.2, 1, 1, 1.2],
            gap="large",
            vertical_alignment="top"
        )

        with brand_col:
            st.image(
                "assets/skillora-mark.svg",
                width=40,
                alt="Skillora AI logo"
            )
            st.markdown("**Skillora AI**")
            st.caption(
                "Practice with purpose. Prepare for your next opportunity "
                "with confidence."
            )

        with links_col:
            st.markdown("**Quick links**")
            if authenticated:
                st.page_link(
                    dashboard_page,
                    label="Dashboard",
                    icon=":material/dashboard:"
                )
                st.page_link(
                    "pages/1_Candidate_Registration.py",
                    label="Profile",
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
                    label="Results",
                    icon=":material/emoji_events:"
                )
                st.page_link(
                    "pages/5_Interview_History.py",
                    label="Interview history",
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
                    label="Create account",
                    icon=":material/person_add:"
                )

        with resources_col:
            st.markdown("**Policies & help**")
            st.page_link(
                "pages/6_Privacy_Policy.py",
                label="Privacy policy",
                icon=":material/lock:"
            )
            st.page_link(
                "pages/7_Cookie_Settings.py",
                label="Cookie settings",
                icon=":material/tune:"
            )
            st.page_link(
                "pages/8_Terms_of_Service.py",
                label="Terms of service",
                icon=":material/description:"
            )
            st.page_link(
                "pages/9_Data_Deletion.py",
                label="Data deletion",
                icon=":material/delete:"
            )
            st.caption("For quick help, open the support chat.")

        with connect_col:
            st.markdown("**Support**")
            st.markdown(
                "Email: [support@example.com](mailto:support@example.com)"
            )
            st.markdown(
                "Phone: [+91 11 0000 0000](tel:+911100000000)"
            )
            st.caption("Sample contact details — replace before publishing.")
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
