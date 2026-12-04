
import streamlit as st

from resume_parser import extract_resume_text
from database import save_candidate
st.title("Candidate registration", icon=":material/person:")
st.caption("Add your profile details and resume to shape your practice questions.")

with st.container(border=True, key="candidate_intro"):
    st.badge("STEP 1 · YOUR PROFILE", icon=":material/assignment_ind:", color="blue")
    st.subheader("Let's get to know you")
    st.write("Enter your details and upload your resume to personalize your interview.")

with st.form("candidate_registration"):

    st.markdown("### Personal Information")

    col1, col2 = st.columns(2)

    with col1:
        name = st.text_input(
            "Full Name",
            placeholder="Enter your full name"
        )

    with col2:
        email = st.text_input(
            "Email Address",
            placeholder="Enter your email"
        )

    st.markdown("### Professional Details")

    col3, col4 = st.columns(2)

    with col3:
        role = st.selectbox(
            "Target Job Role",
            [
                "Python Developer",
                "Data Analyst",
                "Java Developer",
                "Web Developer",
                "Machine Learning Engineer",
                "Other"
            ]
        )

    with col4:
        experience = st.selectbox(
            "Years of Experience",
            [
                "Fresher",
                "Less than 1 year",
                "1-2 years",
                "3-5 years",
                "More than 5 years"
            ]
        )

    st.markdown("### Resume Upload")

    resume = st.file_uploader(
        "Choose your resume",
        type=["pdf"]
    )

    submitted = st.form_submit_button(
        "🚀 Create My Candidate Profile",
        width="stretch"
    )


if submitted:

    if not name.strip() or not email.strip():
        st.error("Please enter your name and email address.")

    elif "@" not in email or "." not in email:
        st.error("Please enter a valid email address.")

    elif resume is None:
        st.error("Please upload your resume in PDF format.")

    else:

        try:

            with st.spinner("Processing your candidate profile..."):

                resume_text = extract_resume_text(resume)

                candidate = {
                    "name": name.strip(),
                    "email": email.strip(),
                    "role": role,
                    "experience": experience,
                    "resume_name": resume.name,
                    "resume_text": resume_text
                }

                save_candidate(
                    candidate["name"],
                    candidate["email"],
                    candidate["role"],
                    candidate["experience"],
                    candidate["resume_name"],
                    candidate["resume_text"]
                )

                st.session_state["candidate"] = candidate

            st.success("Candidate registration completed!")

            st.switch_page("pages/2_Interview_Setup.py")

        except Exception as error:
            st.error(f"Registration Error: {error}")


if st.session_state.get("candidate"):

    candidate = st.session_state["candidate"]

    st.divider()
    st.markdown("## Your Registered Profile")

    with st.container(border=True):
        st.badge("PROFILE READY", icon=":material/check_circle:", color="green")
        st.markdown(f"### {candidate['name']}")
        st.caption(candidate["email"])
        role_col, experience_col, resume_col = st.columns(3, gap="medium")
        role_col.caption("TARGET ROLE")
        role_col.write(candidate["role"])
        experience_col.caption("EXPERIENCE")
        experience_col.write(candidate["experience"])
        resume_col.caption("RESUME")
        resume_col.write(candidate["resume_name"])

    with st.expander("📄 View Extracted Resume Text"):

        st.text_area(
            "Resume Content",
            value=candidate["resume_text"],
            height=250,
            disabled=True,
            key="registration_resume_display"
        )

    if st.button("Continue to Interview Setup", width="stretch"):
        st.switch_page("pages/2_Interview_Setup.py")
