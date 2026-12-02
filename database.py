
import sqlite3


def create_database():

    connection = sqlite3.connect("interview_agent.db")

    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            role TEXT,
            experience TEXT,
            resume_name TEXT,
            resume_text TEXT
        )
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS interview_results (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        candidate_email TEXT NOT NULL,
        question TEXT,
        answer TEXT,
        evaluation TEXT,
        FOREIGN KEY (candidate_email) REFERENCES candidates(email)
    )
""")

    connection.commit()
    connection.close()


def save_candidate(name, email, role, experience,
                   resume_name, resume_text):

    connection = sqlite3.connect("interview_agent.db")

    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO candidates
        (name, email, role, experience, resume_name, resume_text)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        name,
        email,
        role,
        experience,
        resume_name,
        resume_text
    ))

    connection.commit()
    connection.close()


def get_all_candidates():
    connection = sqlite3.connect("interview_agent.db")

    cursor = connection.cursor()

    cursor.execute("SELECT * FROM candidates")

    candidates = cursor.fetchall()

    connection.close()

    return candidates


def save_interview_result(candidate_email, question, answer, evaluation):
    connection = sqlite3.connect("interview_agent.db")
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO interview_results
        (candidate_email, question, answer, evaluation)
        VALUES (?, ?, ?, ?)
    """, (candidate_email, question, answer, evaluation))

    connection.commit()
    connection.close()
