
from pypdf import PdfReader
from io import BytesIO


def extract_resume_text(pdf_file):

    try:
        # Read the uploaded PDF file
        pdf_bytes = pdf_file.getvalue()

        # Create a PDF reader
        pdf_reader = PdfReader(BytesIO(pdf_bytes))

        # Extract text from every page
        resume_text = ""

        for page in pdf_reader.pages:
            text = page.extract_text()

            if text:
                resume_text += text + "\n"

        # Check whether text was extracted
        if not resume_text.strip():
            return "No readable text found in this PDF."

        return resume_text.strip()

    except Exception as error:
        return f"Error reading resume: {error}"
