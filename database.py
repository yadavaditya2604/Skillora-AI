
import sqlite3
import uuid
import json


# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_connection():
    return sqlite3.connect("interview_agent.db")


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

def create_database():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_accounts (
            email TEXT PRIMARY KEY,
            full_name TEXT NOT NULL,
            salt TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS login_sessions (
            token_hash TEXT PRIMARY KEY,
            email TEXT NOT NULL,
            expires_at INTEGER NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            revoked_at TEXT,
            FOREIGN KEY (email) REFERENCES user_accounts(email)
        )
    """)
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
            session_id TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (candidate_email) REFERENCES candidates(email)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS interview_sessions (
            session_id TEXT PRIMARY KEY,
            candidate_email TEXT NOT NULL,
            owner_email TEXT,
            started_at TEXT DEFAULT CURRENT_TIMESTAMP,
            total_questions INTEGER DEFAULT 0,
            status TEXT DEFAULT 'In Progress',
            state_json TEXT,
            FOREIGN KEY (candidate_email) REFERENCES candidates(email)
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS contact_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Safely upgrade existing interview_results tables
    cursor.execute("PRAGMA table_info(interview_results)")
    columns = [column[1] for column in cursor.fetchall()]

    if "session_id" not in columns:
        cursor.execute("""
            ALTER TABLE interview_results
            ADD COLUMN session_id TEXT
        """)

    if "created_at" not in columns:
        cursor.execute("""
            ALTER TABLE interview_results
            ADD COLUMN created_at TEXT
        """)

    cursor.execute("PRAGMA table_info(interview_sessions)")
    session_columns = [column[1] for column in cursor.fetchall()]

    if "owner_email" not in session_columns:
        cursor.execute("""
            ALTER TABLE interview_sessions
            ADD COLUMN owner_email TEXT
        """)

    if "state_json" not in session_columns:
        cursor.execute("""
            ALTER TABLE interview_sessions
            ADD COLUMN state_json TEXT
        """)

    connection.commit()
    connection.close()


def save_contact_message(name, email, message):
    connection = get_connection()
    try:
        connection.execute("""
            INSERT INTO contact_messages (name, email, message)
            VALUES (?, ?, ?)
        """, (name.strip(), email.strip(), message.strip()))
        connection.commit()
    finally:
        connection.close()


# ==========================================
# SAVE CANDIDATE
# ==========================================

def save_candidate(name, email, role, experience,
                   resume_name, resume_text):

    connection = get_connection()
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


# ==========================================
# GET ALL CANDIDATES
# ==========================================

def get_all_candidates():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT * FROM candidates")

    candidates = cursor.fetchall()

    connection.close()

    return candidates


def get_candidate_by_email(email):
    if not email:
        return None

    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT name, email, role, experience, resume_name, resume_text
            FROM candidates
            WHERE lower(email) = lower(?)
            ORDER BY id DESC
            LIMIT 1
        """, (email.strip(),))
        row = cursor.fetchone()
        if row is None:
            return None
        return dict(zip(
            ("name", "email", "role", "experience", "resume_name", "resume_text"),
            row
        ))
    finally:
        connection.close()


def get_candidate_count():
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT COUNT(*) FROM candidates")
        return cursor.fetchone()[0]
    finally:
        connection.close()


# ==========================================
# CREATE INTERVIEW SESSION
# ==========================================

def start_interview_session(candidate_email, total_questions=0, owner_email=None):

    connection = get_connection()
    cursor = connection.cursor()

    session_id = str(uuid.uuid4())

    cursor.execute("""
        INSERT INTO interview_sessions
        (session_id, candidate_email, owner_email, total_questions)
        VALUES (?, ?, ?, ?)
    """, (
        session_id,
        candidate_email,
        owner_email,
        total_questions
    ))

    connection.commit()
    connection.close()

    return session_id


def get_latest_interview_session(owner_email, candidate_email=None):
    if not owner_email and not candidate_email:
        return None

    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT session_id, candidate_email, total_questions, status, state_json
            FROM interview_sessions
            WHERE state_json IS NOT NULL
              AND ((? IS NOT NULL AND lower(owner_email) = lower(?))
               OR (owner_email IS NULL AND ? IS NOT NULL
                   AND lower(candidate_email) = lower(?)))
            ORDER BY started_at DESC, rowid DESC
            LIMIT 1
        """, (owner_email, owner_email, candidate_email, candidate_email))
        row = cursor.fetchone()
        if row is None:
            return None
        return dict(zip(
            ("session_id", "candidate_email", "total_questions", "status", "state_json"),
            row
        ))
    finally:
        connection.close()


def save_interview_session_state(session_id, state):
    if not session_id:
        return

    connection = get_connection()
    try:
        connection.execute("""
            UPDATE interview_sessions
            SET state_json = ?
            WHERE session_id = ?
        """, (json.dumps(state, ensure_ascii=False), session_id))
        connection.commit()
    finally:
        connection.close()


# ==========================================
# SAVE INTERVIEW RESULT
# ==========================================

def save_interview_result(
    candidate_email,
    question,
    answer,
    evaluation,
    session_id=None
):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO interview_results
        (candidate_email, question, answer, evaluation, session_id)
        VALUES (?, ?, ?, ?, ?)
    """, (
        candidate_email,
        question,
        answer,
        evaluation,
        session_id
    ))

    connection.commit()
    connection.close()


# ==========================================
# COMPLETE INTERVIEW SESSION
# ==========================================

def complete_interview_session(session_id):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE interview_sessions
        SET status = 'Completed'
        WHERE session_id = ?
    """, (session_id,))

    connection.commit()
    connection.close()


# ==========================================
# GET INTERVIEW HISTORY
# ==========================================

def get_interview_history(candidate_email=None):

    connection = get_connection()
    cursor = connection.cursor()

    query = """
        SELECT
            s.session_id,
            c.name,
            s.candidate_email,
            c.role,
            s.started_at,
            s.total_questions,
            s.status,
            COUNT(r.id) AS answered_questions

        FROM interview_sessions s

        LEFT JOIN candidates c
            ON s.candidate_email = c.email

        LEFT JOIN interview_results r
            ON s.session_id = r.session_id

    """

    if candidate_email:

        query += " WHERE s.candidate_email = ?"

        cursor.execute(query + """
            GROUP BY s.session_id
            ORDER BY s.started_at DESC
        """, (candidate_email,))

    else:

        cursor.execute(query + """
            GROUP BY s.session_id
            ORDER BY s.started_at DESC
        """)

    history = cursor.fetchall()

    connection.close()

    return history
def get_session_evaluations(session_id):
    if not session_id:
        return []

    connection = sqlite3.connect("interview_agent.db")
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



def get_session_details(session_id):
    if not session_id:
        return []

    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute("""
        SELECT question, answer, evaluation, created_at
        FROM interview_results
        WHERE session_id = ?
        ORDER BY id
    """, (session_id,))
    details = cursor.fetchall()
    connection.close()
    return details
