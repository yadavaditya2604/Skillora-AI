import streamlit as st


st.title("Cookie settings", icon=":material/tune:")
st.warning(
    "Project draft: the login cookie and settings below describe the current "
    "demo. Review them before publishing."
)

st.subheader("Cookies currently used")
st.write(
    "Skillora uses an essential sign-in cookie so you can remain logged in "
    "between visits. It is set for up to 30 days and is marked Secure when the "
    "site is served over HTTPS. The current demo does not add analytics or "
    "advertising cookies."
)

with st.container(border=True):
    st.checkbox(
        "Essential sign-in cookie",
        value=True,
        disabled=True,
        help="Required by the current sign-in feature."
    )
    st.checkbox(
        "Analytics cookies",
        value=False,
        disabled=True,
        help="No analytics cookies are configured in this demo."
    )
    st.caption(
        "Only essential sign-in storage is configured. Sign out to remove your "
        "active login from this browser."
    )
