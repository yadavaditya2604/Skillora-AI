import os
import re
import streamlit as st

from evaluation import generate_pdf_report
from dashboard_page import dashboard_page
st.title("Interview results", icon=":material/emoji_events:")

if "candidate" not in st.session_state:
    st.warning("No candidate information found.")
    if st.button("Go to Registration"):
        st.switch_page("pages/1_Candidate_Registration.py")
    st.stop()


candidate = st.session_state["candidate"]
answers = st.session_state.get("answers", {})
evaluations = st.session_state.get("evaluations", {})

if not answers:
    st.info("No submitted answers are available yet.")
    if st.button("Go to Interview"):
        st.switch_page("pages/3_Interview_Test.py")
    st.stop()


score_pattern = re.compile(
    r"(?im)^\s*(?:\*\*)?\s*(?:\d+[.)]\s*)?"
    r"score(?:\s+out\s+of\s+10)?\s*:?\s*"
    r"(?:\*\*)?\s*(\d+(?:\.\d+)?)\s*(?:/\s*10)?"
)

scores = []

for evaluation in evaluations.values():

    match = score_pattern.search(str(evaluation))

    if match:
        score = float(match.group(1))
        scores.append(min(score, 10))


average_score = sum(scores) / len(scores) if scores else 0
total_answered = len(answers)

with st.container(border=True, key="results_summary"):
    st.badge("INTERVIEW COMPLETED", icon=":material/check_circle:", color="green")
    st.subheader("Your performance summary")
    st.write("Review your answers, AI feedback, and overall score below.")

col1, col2, col3 = st.columns(3)

col1.metric("Questions answered", total_answered, border=True)
col2.metric("Average score", f"{average_score:.1f}/10" if scores else "N/A", border=True)
col3.metric("Candidate", candidate["name"], border=True)

if scores:
    st.markdown("### Overall performance")
    st.progress(min(average_score / 10, 1.0))


st.divider()

st.markdown("## Detailed interview evaluation")

questions = [
    line.strip()
    for line in st.session_state.get("interview_questions", "").split("\n")
    if line.strip()
]

for index in sorted(answers.keys()):

    question_text = (
        questions[index]
        if index < len(questions)
        else f"Question {index + 1}"
    )

    with st.expander(f"Question {index + 1}: {question_text}", expanded=False):

        st.markdown("**Your Answer**")
        st.write(answers[index])

        st.markdown("**AI Evaluation**")
        st.markdown(
            evaluations.get(index, "Evaluation not available.")
        )


st.divider()

st.markdown("## Download interview report")

if st.button(
    "Generate PDF report",
    width="stretch",
    icon=":material/picture_as_pdf:"
):

    try:

        os.makedirs("reports", exist_ok=True)

        results = []

        for index in sorted(answers.keys()):

            question_text = (
                questions[index]
                if index < len(questions)
                else f"Question {index + 1}"
            )

            results.append({
                "question": question_text,
                "answer": answers[index],
                "evaluation": evaluations.get(index, "")
            })

        report_path = "reports/interview_report.pdf"

        generate_pdf_report(
            candidate,
            results,
            report_path
        )

        st.session_state["report_path"] = report_path
        st.success("Your PDF report has been generated.")

    except Exception as error:
        st.error(f"Report Generation Error: {error}")


report_path = st.session_state.get("report_path")

if report_path and os.path.exists(report_path):

    with open(report_path, "rb") as report_file:

        st.download_button(
            "⬇️ Download PDF Report",
            data=report_file,
            file_name="Skillora_AI_Interview_Report.pdf",
            mime="application/pdf",
            width="stretch"
        )


st.divider()

col1, col2 = st.columns(2)

with col1:
    if st.button("View interview history", width="stretch", icon=":material/history:"):
        st.switch_page("pages/5_Interview_History.py")

with col2:
    if st.button(
        "Return to dashboard",
        width="stretch",
        type="primary",
        icon=":material/dashboard:"
    ):
        st.switch_page(dashboard_page)
