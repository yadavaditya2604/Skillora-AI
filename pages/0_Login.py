import streamlit as st

from auth import authenticate_user, create_login_session
from dashboard_page import dashboard_page

if st.session_state.get("user"):
    st.switch_page(dashboard_page)
    st.stop()


intro_col, form_col = st.columns([1.1, 0.9], gap="large", vertical_alignment="center")

with intro_col.container(key="login_intro"):
    st.badge("YOUR INTERVIEW PRACTICE SPACE", icon=":material/auto_awesome:", color="blue")
    st.title("Welcome back.")
    st.write("Sign in to continue preparing for the opportunities ahead.")

    highlights = [
        (":material/record_voice_over:", "Practice with voice or text"),
        (":material/insights:", "Review feedback and interview results"),
        (":material/history:", "Return to previous practice sessions"),
    ]
    for icon, label in highlights:
        st.markdown(f"{icon}　{label}")

with form_col:
    with st.container(border=True, key="login_form_card"):
        st.subheader("Log in to Skillora")
        st.caption("Enter your account details to continue.")
        with st.form("login_form"):
            email = st.text_input("Email address", placeholder="you@example.com")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button(
                "Log in",
                width="stretch",
                type="primary",
                icon=":material/login:",
                key="login_submit"
            )

        if submitted:
            if not email.strip() or not password:
                st.error("Enter your email address and password.")
            else:
                user = authenticate_user(email, password)
                if user:
                    token = create_login_session(user["email"])
                    st.session_state["user"] = user
                    st.session_state["auth_session_token"] = token
                    st.session_state["_pending_login_cookie"] = token
                    st.rerun()
                else:
                    st.error("Email or password is incorrect.")

        st.caption("New to Skillora?")
        st.page_link(
            "pages/0_Signup.py",
            label="Create an account",
            icon=":material/arrow_forward:"
        )
