import streamlit as st


def dashboard():
    st.title("Your interview workspace", icon=":material/dashboard:")
    st.caption("A focused path from profile setup to thoughtful feedback.")

    with st.container(border=True, key="dashboard_hero"):
        st.badge(
            "SKILLORA AI · PERSONAL PRACTICE",
            icon=":material/auto_awesome:",
            color="blue"
        )
        st.space("small")
        st.header("Build confidence, one answer at a time")
        st.write(
            "Prepare for your target role, practice with voice or text, "
            "and keep your interview feedback close at hand."
        )

    candidate = st.session_state.get("candidate")
    interview_status = (
        "Completed" if st.session_state.get("interview_session_completed") else
        "In progress" if st.session_state.get("interview_questions") else
        "Not started"
    )

    st.space("medium")
    candidate_col, status_col = st.columns(2, gap="medium")
    candidate_col.metric(
        "Current candidate",
        candidate["name"] if candidate else "Not registered",
        border=True
    )
    status_col.metric("Interview status", interview_status, border=True)

    st.space("large")
    st.subheader("Choose your next step")
    st.caption("Move through the interview flow or review a completed session.")

    actions = [
        (
            "dashboard_action_profile",
            ":material/person:",
            "Candidate profile",
            "Add your details and resume.",
            "Open profile",
            "pages/1_Candidate_Registration.py"
        ),
        (
            "dashboard_action_setup",
            ":material/tune:",
            "Interview setup",
            "Prepare questions for your target role.",
            "Set up interview",
            "pages/2_Interview_Setup.py"
        ),
        (
            "dashboard_action_practice",
            ":material/record_voice_over:",
            "Practice interview",
            "Answer one question at a time and get feedback.",
            "Start practice",
            "pages/3_Interview_Test.py"
        ),
        (
            "dashboard_action_results",
            ":material/emoji_events:",
            "Results and reports",
            "Review your evaluation and download a report.",
            "View results",
            "pages/4_Results.py"
        ),
    ]

    for start in range(0, len(actions), 2):
        columns = st.columns(2, gap="medium")
        for column, (key, icon, title, description, label, page) in zip(
            columns,
            actions[start:start + 2]
        ):
            with column.container(border=True, height="stretch", key=key):
                st.markdown(f"#### {icon} {title}")
                st.write(description)
                st.space("small")
                if st.button(
                    label,
                    key=f"dashboard_{page}",
                    width="stretch",
                    type="primary" if "Practice" in title else "secondary"
                ):
                    st.switch_page(page)

    st.space("medium")
    with st.container(border=True):
        history_col, button_col = st.columns([3, 1], vertical_alignment="center")
        history_col.markdown("### :material/history: Interview history")
        history_col.write("Return to past sessions, answers, and AI feedback.")
        if button_col.button(
            "View history",
            width="stretch",
            icon=":material/arrow_forward:"
        ):
            st.switch_page("pages/5_Interview_History.py")


# Shared page object lets other pages return to the dashboard reliably.
dashboard_page = st.Page(dashboard, title="Dashboard", icon=":material/dashboard:", default=True)
