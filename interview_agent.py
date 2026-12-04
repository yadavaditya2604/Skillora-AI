
import os
from dotenv import load_dotenv
from google import genai

from database import get_connection

# Load API key from .env file
load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

# Select the Gemini model
MODEL = "gemini-3.5-flash-lite"


def generate_interview_questions(
    candidate_name,
    role,
    experience,
    resume_text
):

    if not API_KEY:
        return "ERROR: Gemini API key is missing. Please configure your .env file."

    try:
        # Connect to Gemini
        client = genai.Client(api_key=API_KEY)

        # Prepare the interview prompt
        prompt = f"""
        You are an experienced professional technical interviewer.

        Candidate Name: {candidate_name}
        Job Role: {role}
        Experience Level: {experience}

        Candidate Resume:
        {resume_text[:12000]}

        Your task:
        Generate 8 personalized interview questions.

        Requirements:
        1. Ask questions relevant to the selected job role.
        2. Consider the candidate's experience level.
        3. Include questions based on skills mentioned in the resume.
        4. Include technical and practical questions.
        5. Include at least one problem-solving question.
        6. Start with an introductory question.
        7. Arrange questions from easy to difficult.

        Return only a numbered list of 8 questions.
        """

        # Generate questions using Gemini
        response = client.models.generate_content(
            model=MODEL,
            contents=prompt
        )

        return response.text

    except Exception as error:
        return f"AI ERROR: {error}"
    

def evaluate_answer(question, answer, role, experience):
    if not API_KEY:
        return "ERROR: Gemini API key is missing."

    try:
        client = genai.Client(api_key=API_KEY)

        prompt = f"""
        You are an expert technical interviewer.

        Job Role: {role}
        Experience Level: {experience}

        Interview Question:
        {question}

        Candidate Answer:
        {answer}

        Evaluate this answer fairly.

        IMPORTANT: Always begin your response with the score in this exact format:
        Score: X/10

        Replace X with a numerical score between 0 and 10.
        Do not change this format.

        After the score, provide:

        1. What the candidate did well
        2. Areas for improvement
        3. A suggested better answer

        Be supportive and constructive.
        """

        response = client.models.generate_content(
            model=MODEL,
            contents=prompt
        )

        return response.text

    except Exception as error:
        return f"AI ERROR: {error}"


def generate_support_reply(messages):
    """Answer general Skillora usage questions without accessing user data."""
    if not API_KEY:
        return (
            "The AI support chat is unavailable because the Gemini API key "
            "is not configured. Please use the Contact us form for help."
        )

    recent_messages = []
    for message in (messages or [])[-10:]:
        role = message.get("role", "")
        content = str(message.get("content", "")).strip()
        if role in {"user", "assistant"} and content:
            recent_messages.append(f"{role.title()}: {content[:1200]}")

    prompt = f"""
You are Skillora AI's friendly support assistant.

Help users with the features in this interview-practice app:
- Create an account, sign in, and complete a candidate profile.
- Upload a PDF resume and generate personalized interview questions.
- Answer one timed question at a time by typing or using voice recording.
- Submit answers for AI feedback and review results or interview history.
- Use the contact form for support requests.

Keep replies short, clear, and practical. Do not claim you can access a user's
account, resume, recordings, database, or interview results. Never ask for
passwords, API keys, or other secrets. Do not invent policies, contact details,
or features. If a question needs account-specific help, direct the user to the
Contact us form. Be transparent that AI feedback can be imperfect.

Recent conversation:
{chr(10).join(recent_messages)}

Reply to the latest user message.
"""

    try:
        client = genai.Client(api_key=API_KEY)
        response = client.models.generate_content(
            model=MODEL,
            contents=prompt
        )
        answer = (getattr(response, "text", None) or "").strip()
        return answer or (
            "I couldn't prepare a reply just now. Please try again or use the "
            "Contact us form."
        )
    except Exception:
        return (
            "I couldn't reach the support assistant just now. Please try again "
            "or use the Contact us form."
        )

def get_session_evaluations(session_id):
    if not session_id:
        return []

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT evaluation
        FROM interview_results
        WHERE session_id = ?
        ORDER BY id
    """, (session_id,))

    evaluations = cursor.fetchall()
    connection.close()

    return [
        row[0] for row in evaluations
        if row[0]
    ]


