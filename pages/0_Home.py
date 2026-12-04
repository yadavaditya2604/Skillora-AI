import streamlit as st

from database import get_candidate_count


hero_col, preview_col = st.columns([1.1, 0.9], gap="large", vertical_alignment="center")

with hero_col.container(key="home_hero"):
    st.badge(
        "PERSONALIZED INTERVIEW PRACTICE",
        icon=":material/auto_awesome:",
        color="blue"
    )
    st.title("Practice with purpose. Show up with confidence.")
    st.write(
        "Prepare for your next opportunity with role-focused questions, "
        "voice or written answers, and clear AI feedback."
    )
    with st.container(horizontal=True, vertical_alignment="center", gap="small"):
        if st.button(
            "Start practicing",
            type="primary",
            icon=":material/arrow_forward:",
            key="home_start_practice"
        ):
            st.switch_page("pages/0_Signup.py")
        st.page_link(
            "pages/0_Login.py",
            label="I already have an account",
            icon=":material/login:"
        )
    st.caption("Build a profile · Practice one question at a time · Review your progress")

with preview_col:
    with st.container(border=True, key="home_preview"):
        st.badge(
            "PRACTICE PREVIEW",
            icon=":material/record_voice_over:",
            color="violet"
        )
        st.space("small")
        st.caption("EXAMPLE · PYTHON DEVELOPER")
        st.subheader("Tell me about a project where you solved a challenging problem.")
        st.caption("One focused question · Time to think · Space to respond")
        with st.container(border=True):
            st.caption("YOUR RESPONSE")
            st.write("Type your answer or respond by voice during your practice session.")
        st.caption("Voice and text answers · Question timer · AI feedback")

try:
    registered_candidates = get_candidate_count()
except Exception:
    registered_candidates = 0

with st.container(
    horizontal=True,
    vertical_alignment="center",
    gap="medium",
    border=True,
    key="home_registration_count"
):
    st.metric("Registered candidates", registered_candidates)
    st.caption("Interview practice starts with one focused session.")


st.space("large")
st.subheader("A clear path from preparation to progress")
st.caption("Everything you need for a focused practice session, in one place.")

steps = [
    (
        "home_step_profile",
        ":material/person:",
        "Set up your profile",
        "Add your role, experience, and resume to shape your practice."
    ),
    (
        "home_step_practice",
        ":material/question_answer:",
        "Practice your answers",
        "Work through role-focused questions with voice or text responses."
    ),
    (
        "home_step_feedback",
        ":material/insights:",
        "Learn from feedback",
        "Review AI evaluations, interview results, and previous sessions."
    ),
]

step_columns = st.columns(3, gap="medium")
for column, (key, icon, title, description) in zip(step_columns, steps):
    with column.container(border=True, height="stretch", key=key):
        st.markdown(icon)
        st.markdown(f"#### {title}")
        st.write(description)


st.space("large")
with st.container(border=True, key="home_cta"):
    action_col, button_col = st.columns([3, 1], vertical_alignment="center")
    action_col.subheader("Make your next practice session count")
    action_col.caption("Create an account to get started with your interview workspace.")
    if button_col.button(
        "Create account",
        type="primary",
        icon=":material/arrow_forward:",
        width="stretch",
        key="home_create_account"
    ):
        st.switch_page("pages/0_Signup.py")

st.space("small")
st.caption("Skillora AI · Interview practice built around your goals")
