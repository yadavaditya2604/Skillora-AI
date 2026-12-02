
import os
from dotenv import load_dotenv
from google import genai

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

        Provide:

        1. Score out of 10
        2. What the candidate did well
        3. Areas for improvement
        4. A suggested better answer

        Be supportive and constructive.
        """

        response = client.models.generate_content(
            model=MODEL,
            contents=prompt
        )

        return response.text

    except Exception as error:
        return f"AI ERROR: {error}"


