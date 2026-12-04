import streamlit as st

from question_page_registry import get_question_page


if "candidate" in st.session_state and "interview_questions" in st.session_state:
    current = st.session_state.get("current_question", 0)
    question_page = get_question_page(current)
    if question_page is not None:
        st.switch_page(question_page)
        st.stop()

st.title("Interview practice", icon=":material/record_voice_over:")
st.info("Complete interview setup to open your first question page.")

if st.button("Go to interview setup", type="primary"):
    st.switch_page("pages/2_Interview_Setup.py")
