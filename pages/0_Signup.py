import re

import streamlit as st

from auth import create_login_session, create_user
from dashboard_page import dashboard_page

if st.session_state.get("user"):
    st.switch_page(dashboard_page)
    st.stop()


intro_col, form_col = st.columns([1.1, 0.9], gap="large", vertical_alignment="center")

with intro_col.container(key="signup_intro"):
    st.badge("START WITH A PLAN", icon=":material/auto_awesome:", color="violet")
    st.title("Make every practice session count.")
    st.write(
        "Create your Skillora account and build a focused interview "
        "practice routine around your goals."
    )
    st.markdown(":material/person: Add your target role and experience")
    st.markdown(":material/question_answer: Practice with voice or written answers")
    st.markdown(":material/insights: Learn from clear AI feedback")

with form_col:
    with st.container(border=True, key="signup_form_card"):
        st.subheader("Create your account")
        st.caption("A few details will get your workspace ready.")
        with st.form("signup_form"):
            full_name = st.text_input("Full name", placeholder="Your name")
            email = st.text_input("Email address", placeholder="you@example.com")
            password = st.text_input(
                "Password",
                type="password",
                help="Use at least 8 characters."
            )
            confirm_password = st.text_input("Confirm password", type="password")
            submitted = st.form_submit_button(
                "Create account",
                width="stretch",
                type="primary",
                icon=":material/arrow_forward:",
                key="signup_submit"
            )

        if submitted:
            normalized_email = email.strip().lower()
            if not full_name.strip():
                st.error("Enter your name.")
            elif not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", normalized_email):
                st.error("Enter a valid email address.")
            elif len(password) < 8:
                st.error("Use a password with at least 8 characters.")
            elif password != confirm_password:
                st.error("The passwords do not match.")
            elif not create_user(full_name, normalized_email, password):
                st.error("An account with this email already exists. Log in instead.")
            else:
                normalized_name = full_name.strip()
                st.session_state["user"] = {
                    "name": normalized_name,
                    "email": normalized_email
                }
                token = create_login_session(normalized_email)
                st.session_state["auth_session_token"] = token
                st.session_state["_pending_login_cookie"] = token
                st.success("Account created. Continue by setting up your profile.")
                st.rerun()

        st.caption("Already have an account?")
        st.page_link(
            "pages/0_Login.py",
            label="Log in",
            icon=":material/arrow_forward:"
        )
