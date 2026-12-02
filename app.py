from interview_agent import generate_interview_questions, evaluate_answer
import streamlit as st
from resume_parser import extract_resume_text
from database import create_database, save_candidate, save_interview_result
from evaluation import generate_pdf_report

# Create database when application starts
create_database()
# Page configuration
st.set_page_config(
    page_title="AI Interview Agent",
    page_icon="🎯",
    layout="centered"
)

# Main heading
st.title("🎯 AI Interview Agent")
st.subheader("Your Personal AI-Powered Interview Platform")

st.write(
    "Register below to begin your interview preparation."
)

st.divider()

# Candidate registration form
st.header("Candidate Registration")

with st.form("candidate_registration"):

    name = st.text_input("Full Name")

    email = st.text_input("Email Address")

    role = st.selectbox(
        "Select Job Role",
        [
            "Python Developer",
            "Data Analyst",
            "Java Developer",
            "Web Developer",
            "Machine Learning Engineer",
            "Other"
        ]
    )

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

    resume = st.file_uploader(
        "Upload Your Resume (PDF)",
        type=["pdf"]
    )

    submitted = st.form_submit_button(
        "Register and Continue"
    )


# Process registration
if submitted:

    if not name.strip() or not email.strip():
        st.error("Please enter your name and email address.")

    elif "@" not in email or "." not in email:
        st.error("Please enter a valid email address.")

    elif resume is None:
        st.error("Please upload your resume in PDF format.")

    else:
        # Extract resume text
        resume_text = extract_resume_text(resume)

        # Save candidate information in session
        st.session_state["candidate"] = {
            "name": name.strip(),
            "email": email.strip(),
            "role": role,
            "experience": experience,
            "resume_name": resume.name,
            "resume_text": resume_text
        }

        # Save candidate information in database
        save_candidate(
            name.strip(),
            email.strip(),
            role,
            experience,
            resume.name,
            resume_text
        )

        st.success("Registration completed successfully!")
        st.success("Candidate details saved successfully!")


# Display registered candidate details
if "candidate" in st.session_state:

    candidate = st.session_state["candidate"]

    st.divider()
    st.header("Your Registration Details")

    st.write("**Name:**", candidate["name"])
    st.write("**Email:**", candidate["email"])
    st.write("**Job Role:**", candidate["role"])
    st.write("**Experience:**", candidate["experience"])
    st.write("**Resume:**", candidate["resume_name"])
    # Display extracted resume text
    with st.expander("View Extracted Resume Text"):
        st.write(candidate["resume_text"])

    st.info(
        "Your registration is complete. "
        "The AI interview feature will be added next."
    )
    st.divider()

st.header("🤖 AI Interview")

if st.button("Generate My Interview Questions"):

    with st.spinner("AI is preparing your personalized interview..."):

        candidate = st.session_state["candidate"]

        questions = generate_interview_questions(
            candidate["name"],
            candidate["role"],
            candidate["experience"],
            candidate["resume_text"]
        )

        st.session_state["interview_questions"] = questions


if "interview_questions" in st.session_state:

    questions = [
        line.strip()
        for line in st.session_state["interview_questions"].split("\n")
        if line.strip()
    ]

    if not questions:
        st.warning("No interview questions were generated.")

    else:
        if "current_question" not in st.session_state:
            st.session_state["current_question"] = 0

        if "answers" not in st.session_state:
            st.session_state["answers"] = {}

        if "evaluations" not in st.session_state:
            st.session_state["evaluations"] = {}

        if "show_evaluation" not in st.session_state:
            st.session_state["show_evaluation"] = False

        current = st.session_state["current_question"]

        st.divider()
        st.subheader("🎤 Your AI Interview")

        st.write(f"Question {current + 1} of {len(questions)}")
        st.progress((current + 1) / len(questions))

        st.markdown(f"### {questions[current]}")

        if not st.session_state["show_evaluation"]:

            answer = st.text_area(
                "Type your answer here:",
                key=f"answer_{current}"
            )

            if st.button("Submit Answer"):

                if answer.strip():

                    st.session_state["answers"][current] = answer

                    with st.spinner("AI is evaluating your answer..."):

                        evaluation = evaluate_answer(
                            questions[current],
                            answer,
                            st.session_state["candidate"]["role"],
                            st.session_state["candidate"]["experience"]
                        )

                    st.session_state["evaluations"][current] = evaluation
                    st.session_state["show_evaluation"] = True
                    save_interview_result(
                        st.session_state["candidate"]["email"],
                        questions[current],
                        answer,
                        evaluation
                    )

                    st.rerun()

                else:
                    st.warning("Please enter your answer before continuing.")

        else:

            st.subheader("🤖 AI Answer Evaluation")

            st.markdown(
                st.session_state["evaluations"][current]
            )

            if current < len(questions) - 1:

                if st.button("Next Question"):

                    st.session_state["current_question"] += 1
                    st.session_state["show_evaluation"] = False
                    st.rerun()

            else:
                st.success("You have completed all interview questions!")
                st.balloons()

if (
    "interview_questions" in st.session_state
    and st.session_state.get("show_evaluation", False)
    and st.session_state["current_question"] == len([
        line.strip()
        for line in st.session_state["interview_questions"].split("\n")
        if line.strip()
    ]) - 1
):

    if st.button("Generate Interview Report"):

        results = []

        for index, question in enumerate([
            line.strip()
            for line in st.session_state["interview_questions"].split("\n")
            if line.strip()
        ]):

            if index in st.session_state["answers"]:
                results.append({
                    "question": question,
                    "answer": st.session_state["answers"][index],
                    "evaluation": st.session_state["evaluations"][index]
                })

        report_path = "reports/interview_report.pdf"

        generate_pdf_report(
            st.session_state["candidate"],
            results,
            report_path
        )

        with open(report_path, "rb") as pdf_file:
            st.download_button(
                label="Download PDF Report",
                data=pdf_file,
                file_name="AI_Interview_Report.pdf",
                mime="application/pdf"
            )


