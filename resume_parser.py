
from io import BytesIO

from pypdf import PdfReader


_MAX_RESUME_BYTES = 10 * 1024 * 1024


def extract_resume_text(pdf_file):
    """Validate and extract readable text from an uploaded PDF resume."""
    if pdf_file is None:
        raise ValueError("Please upload a valid PDF resume.")

    pdf_bytes = pdf_file.getvalue() if hasattr(pdf_file, "getvalue") else pdf_file.read()
    if not pdf_bytes:
        raise ValueError("The uploaded PDF file is empty. Please upload a valid PDF resume.")

    if len(pdf_bytes) > _MAX_RESUME_BYTES:
        raise ValueError("The uploaded PDF exceeds the 10 MB size limit. Please upload a smaller PDF.")

    try:
        pdf_reader = PdfReader(BytesIO(pdf_bytes))
    except Exception as error:
        raise ValueError(
            "Could not read this PDF file. Please upload a valid, uncorrupted PDF resume."
        ) from error

    if getattr(pdf_reader, "is_encrypted", False):
        try:
            decrypted = pdf_reader.decrypt("")
        except Exception:
            decrypted = 0
        if not decrypted:
            raise ValueError(
                "This PDF is password-protected. Please upload an unlocked PDF resume."
            )

    if not pdf_reader.pages:
        raise ValueError("The uploaded PDF has no pages. Please upload a valid PDF resume.")

    extracted_pages = []
    for page in pdf_reader.pages:
        try:
            text = page.extract_text()
        except Exception as error:
            raise ValueError(
                "Could not extract text from this PDF file. Please upload a valid PDF resume."
            ) from error
        if text and text.strip():
            extracted_pages.append(text.strip())

    resume_text = "\n".join(extracted_pages).strip()
    if not resume_text:
        raise ValueError(
            "No readable text was found in this PDF. Please upload a text-based PDF resume "
            "(not a scanned image)."
        )

    return resume_text
