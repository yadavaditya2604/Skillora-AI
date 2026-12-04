import streamlit as st


st.title("Privacy policy", icon=":material/lock:")
st.warning(
    "Project draft: review and complete this notice before publishing the app. "
    "The support email and phone shown in the footer are sample placeholders."
)

st.subheader("Information handled by this app")
st.write(
    "The app can store account name and email, candidate profile details, "
    "resume text, interview questions, answers, AI evaluations, interview "
    "history, and messages sent through the contact form. This demo stores "
    "these records in its SQLite database on the app host."
)

st.subheader("AI processing")
st.write(
    "When questions are generated, the app sends candidate and resume details "
    "to Google Gemini. When an answer is evaluated, it sends the question, "
    "answer, role, and experience level. Do not upload information unless you "
    "have permission to use it."
)

st.subheader("Retention and deletion")
st.write(
    "This demo does not currently define an automatic retention schedule or "
    "provide self-service deletion. See the Data deletion page for the current "
    "project process."
)

st.caption(
    "This is a project notice, not a finalized legal policy. Update it to match "
    "your hosting, data retention, and support arrangements before launch."
)
