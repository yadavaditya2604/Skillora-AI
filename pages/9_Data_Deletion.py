import streamlit as st

_DATA_RIGHTS_NOTE = (
    "Notice: This page outlines user privacy rights and illustrates how privacy request workflows "
    "are presented. The request preview panel below is non-operational and does not submit requests, "
    "export files, or delete database records."
)

st.badge("DATA RIGHTS", icon=":material/shield_person:", color="blue")
st.title("Data Rights & Data Deletion")
st.caption("Overview of personal data access, correction, export, retention, and deletion rights.")

st.info(_DATA_RIGHTS_NOTE, icon=":material/info:")

with st.container(border=True, key="legal_card"):
    st.markdown(
        """
### 1. Access to Personal Information
Account holders may review the profile information, interview history metadata, and stored responses associated with their signed-in account.

### 2. Data Correction
You can review and update profile details—such as your full name, profession category, target job role, years of experience, and uploaded resume—directly from **Candidate Profile** before starting new interviews.

### 3. Data Export
In a commercial deployment, a **Data Export** workflow provides a portable copy (such as structured JSON or PDF archives) of interview transcripts, coaching evaluations, and profile details. Individual interview assessment PDFs can be downloaded anytime from **Results**.

### 4. Account Deletion
A full production service supports complete account closure to permanently remove login credentials and associated account access following identity verification.

### 5. Personal Data Deletion
In your Skillora AI workspace, individual saved or completed interview sessions can be removed directly from **Dashboard** or **Interview History**. The interactive request controls below provide an illustrative preview of formal request options only.

### 6. Data Retention
Practice profiles, saved sessions, and evaluation histories remain stored in the application's local SQLite database while active or until removed through workspace controls or local maintenance. Production platforms publish fixed retention windows for backups and logs.

### 7. Privacy Questions and Complaints
- **Privacy Contact:** `privacy@skillora.example` *(illustrative contact address — not monitored or operational)*
- Users in formal commercial jurisdictions may also contact their relevant data-protection supervisory authority with privacy concerns.
"""
    )

st.space("small")

with st.container(border=True, key="data_rights_demo_ui"):
    st.subheader("Request Preview")
    st.warning(
        "Non-Operational Preview: Selecting an option below does NOT connect to the "
        "database, export real files, delete accounts, or submit a live privacy request."
    )

    request_type = st.selectbox(
        "Example request type",
        [
            "Request Copy / Data Export",
            "Request Profile Data Correction",
            "Delete Personal Practice History",
            "Delete Complete Account",
            "Ask a Privacy Question",
        ],
        key="demo_data_rights_type",
    )
    sample_note = st.text_area(
        "Request notes (preview only — not transmitted or stored)",
        placeholder="Describe what a user would typically include in a privacy or data deletion inquiry...",
        height=90,
        key="demo_data_rights_note",
    )
    if st.button(
        "Request Preview",
        type="secondary",
        icon=":material/visibility:",
        key="demo_data_rights_preview_btn",
    ):
        st.info(
            f"Preview Only ({request_type}): No request was submitted, "
            "and no personal data was exported, modified, or deleted."
        )

st.space("small")
nav1, nav2 = st.columns(2, gap="small")
with nav1:
    st.page_link("pages/6_Privacy_Policy.py", label="Read Privacy Policy", icon=":material/lock:", width="stretch")
with nav2:
    st.page_link("pages/13_Legal_Policies.py", label="Back to Legal & Policies", icon=":material/gavel:", width="stretch")
