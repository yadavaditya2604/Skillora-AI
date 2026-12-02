
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.lib import colors


def generate_pdf_report(candidate, results, output_path):

    document = SimpleDocTemplate(
        output_path,
        pagesize=A4
    )

    styles = getSampleStyleSheet()
    content = []

    content.append(
        Paragraph("AI Interview Performance Report", styles["Title"])
    )
    content.append(Spacer(1, 0.3 * inch))

    content.append(
        Paragraph(f"Candidate Name: {candidate['name']}", styles["Normal"])
    )
    content.append(
        Paragraph(f"Email: {candidate['email']}", styles["Normal"])
    )
    content.append(
        Paragraph(f"Job Role: {candidate['role']}", styles["Normal"])
    )
    content.append(
        Paragraph(f"Experience: {candidate['experience']}", styles["Normal"])
    )

    content.append(Spacer(1, 0.3 * inch))

    for index, result in enumerate(results, start=1):

        content.append(
            Paragraph(f"Question {index}", styles["Heading2"])
        )

        content.append(
            Paragraph(f"Question: {result['question']}", styles["Normal"])
        )

        content.append(
            Paragraph(f"Candidate Answer: {result['answer']}", styles["Normal"])
        )

        content.append(
            Paragraph(f"AI Evaluation: {result['evaluation']}", styles["Normal"])
        )

        content.append(Spacer(1, 0.2 * inch))

    document.build(content)
