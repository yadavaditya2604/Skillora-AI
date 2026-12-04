import streamlit as st


st.title("Data deletion", icon=":material/delete:")
st.warning(
    "Project draft: the footer support email and phone are sample placeholders "
    "and must be replaced before launch."
)

st.subheader("Current demo process")
st.write(
    "The current demo does not include an automatic or self-service data "
    "deletion workflow. Contact-form messages are saved in the app database; "
    "they are not emailed automatically. The project operator must review and "
    "handle requests, including removing applicable records from the database."
)

st.info(
    "Before publishing, replace the sample support contacts and define a real "
    "process for verifying and completing deletion requests."
)
