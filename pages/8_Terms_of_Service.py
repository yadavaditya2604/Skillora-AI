import streamlit as st


st.title("Terms of service", icon=":material/description:")
st.warning(
    "Project draft: these notes are not a complete set of legal terms. Review "
    "them before publishing the app."
)

st.subheader("Practice use")
st.write(
    "Skillora is intended to help people practise interview answers. Questions "
    "and feedback are AI-generated and may be incomplete or inaccurate. Review "
    "them yourself; do not use them as the sole basis for hiring or employment "
    "decisions."
)

st.subheader("Your uploads and answers")
st.write(
    "Only upload resumes and other information that you have permission to use. "
    "Avoid entering passwords, payment details, or unrelated sensitive data "
    "into the interview or support chat."
)

st.caption(
    "Add the final service terms, operator details, and any required notices "
    "before making the website public."
)
