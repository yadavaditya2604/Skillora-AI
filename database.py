from datetime import datetime
import json
import os
from pathlib import Path
import threading
import uuid

from dotenv import load_dotenv
from sqlalchemy import (
    BigInteger,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    Table,
    Text,
    create_engine,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.pool import NullPool

from profession_catalog import infer_profession_category

load_dotenv()

_DEFAULT_DB_PATH = Path(__file__).resolve().parent / "interview_agent.db"
DB_PATH = _DEFAULT_DB_PATH
_DB_INIT_LOCK = threading.RLock()
_INITIALIZED_DB_URLS = set()
_ENGINE_CACHE = {}

metadata = MetaData()

user_accounts_table = Table(
    "user_accounts",
    metadata,
    Column("email", Text, primary_key=True),
    Column("full_name", Text, nullable=False),
    Column("salt", Text, nullable=False),
    Column("password_hash", Text, nullable=False),
    Column("created_at", DateTime(timezone=True), server_default=text("CURRENT_TIMESTAMP")),
)

login_sessions_table = Table(
    "login_sessions",
    metadata,
    Column("token_hash", Text, primary_key=True),
    Column("email", Text, ForeignKey("user_accounts.email"), nullable=False),
    Column("expires_at", BigInteger, nullable=False),
    Column("created_at", DateTime(timezone=True), server_default=text("CURRENT_TIMESTAMP")),
    Column("revoked_at", DateTime(timezone=True), nullable=True),
)

candidates_table = Table(
    "candidates",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("name", Text, nullable=False),
    Column("email", Text, nullable=False),
    Column("role", Text, nullable=True),
    Column("experience", Text, nullable=True),
    Column("resume_name", Text, nullable=True),
    Column("resume_text", Text, nullable=True),
)

interview_sessions_table = Table(
    "interview_sessions",
    metadata,
    Column("session_id", Text, primary_key=True),
    Column("candidate_email", Text, nullable=False),
    Column("owner_email", Text, nullable=True),
    Column("started_at", DateTime(timezone=True), server_default=text("CURRENT_TIMESTAMP")),
    Column("total_questions", Integer, server_default=text("0")),
    Column("status", Text, server_default=text("'In Progress'")),
    Column("state_json", Text().with_variant(JSONB, "postgresql"), nullable=True),
)

interview_results_table = Table(
    "interview_results",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("candidate_email", Text, nullable=False),
    Column("question", Text, nullable=True),
    Column("answer", Text, nullable=True),
    Column("evaluation", Text, nullable=True),
    Column("session_id", Text, ForeignKey("interview_sessions.session_id"), nullable=True),
    Column("created_at", DateTime(timezone=True), server_default=text("CURRENT_TIMESTAMP")),
)

contact_messages_table = Table(
    "contact_messages",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("name", Text, nullable=False),
    Column("email", Text, nullable=False),
    Column("message", Text, nullable=False),
    Column("created_at", DateTime(timezone=True), server_default=text("CURRENT_TIMESTAMP")),
)


def normalize_database_url(raw_url):
    """Normalize PostgreSQL URLs to use psycopg 3 (`postgresql+psycopg://`)."""
    url = str(raw_url or "").strip()
    if not url:
        return ""
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://"):]
    if url.startswith("postgresql+psycopg2://"):
        return "postgresql+psycopg://" + url[len("postgresql+psycopg2://"):]
    return url


def _get_config_value(key):
    """Read configuration from environment variables first, then Streamlit secrets."""
    val = os.getenv(key)
    if isinstance(val, str) and val.strip():
        return val.strip()

    try:
        import streamlit as st

        secrets = getattr(st, "secrets", None)
        if secrets is not None:
            direct = secrets.get(key)
            if isinstance(direct, str) and direct.strip():
                return direct.strip()
            for section in ("database", "postgres", "neon", "secrets"):
                nested = secrets.get(section)
                if isinstance(nested, dict):
                    nested_val = nested.get(key)
                    if isinstance(nested_val, str) and nested_val.strip():
                        return nested_val.strip()
    except Exception:
        pass
    return ""


def get_database_url():
    """Resolve the active SQLAlchemy URL.

    If `DB_PATH` was overridden (for local/temp unit tests), honor SQLite at `DB_PATH`
    first so tests stay isolated from any configured `DATABASE_URL`.
    """
    current_path = Path(DB_PATH).resolve()
    if current_path != _DEFAULT_DB_PATH.resolve():
        return f"sqlite:///{current_path.as_posix()}"

    env_url = normalize_database_url(_get_config_value("DATABASE_URL"))
    if env_url:
        return env_url

    return f"sqlite:///{current_path.as_posix()}"


def get_engine(database_url=None):
    """Return a cached SQLAlchemy Engine configured for SQLite or cloud PostgreSQL."""
    url = normalize_database_url(database_url) if database_url else get_database_url()
    with _DB_INIT_LOCK:
        engine = _ENGINE_CACHE.get(url)
        if engine is not None:
            return engine

        if url.startswith("sqlite:"):
            engine = create_engine(
                url,
                future=True,
                poolclass=NullPool,
                connect_args={"check_same_thread": False},
            )
        else:
            engine = create_engine(
                url,
                future=True,
                pool_pre_ping=True,
                pool_recycle=280,
                pool_size=5,
                max_overflow=5,
                connect_args={"connect_timeout": 10},
            )
        _ENGINE_CACHE[url] = engine
        return engine


def dispose_engines():
    """Dispose cached engines cleanly (used by tests before removing temp DBs)."""
    with _DB_INIT_LOCK:
        for engine in _ENGINE_CACHE.values():
            try:
                engine.dispose()
            except Exception:
                pass
        _ENGINE_CACHE.clear()
        _INITIALIZED_DB_URLS.clear()


def get_connection():
    """Legacy-compatible SQLAlchemy connection context helper."""
    return get_engine().connect()


def _parse_state_json(raw_state):
    if isinstance(raw_state, dict):
        return raw_state
    if not raw_state:
        return {}
    try:
        parsed = json.loads(raw_state)
        return parsed if isinstance(parsed, dict) else {}
    except (TypeError, ValueError):
        return {}


def _as_state_json_str(raw_state):
    if raw_state is None:
        return None
    if isinstance(raw_state, dict):
        return json.dumps(raw_state, ensure_ascii=False)
    return str(raw_state)


def _format_ts(value):
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    return str(value)


def _session_order_clause(engine, alias="s"):
    prefix = f"{alias}." if alias else ""
    if engine.dialect.name == "sqlite":
        return f"{prefix}started_at DESC, {prefix}rowid DESC"
    return f"{prefix}started_at DESC NULLS LAST, {prefix}session_id DESC"


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

def create_database():
    url = get_database_url()
    with _DB_INIT_LOCK:
        if url in _INITIALIZED_DB_URLS:
            return
        engine = get_engine(url)
        # Keep schema DDL out of PostgreSQL application startup (Alembic owns PG schemas).
        # For SQLite (including temporary test DBs), initialize missing tables safely.
        if engine.dialect.name == "sqlite":
            metadata.create_all(engine, checkfirst=True)
        _INITIALIZED_DB_URLS.add(url)


def save_contact_message(name, email, message):
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(
            text("""
                INSERT INTO contact_messages (name, email, message)
                VALUES (:name, :email, :message)
            """),
            {"name": name.strip(), "email": email.strip(), "message": message.strip()},
        )


# ==========================================
# SAVE CANDIDATE
# ==========================================

def save_candidate(name, email, role, experience, resume_name, resume_text):
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(
            text("""
                INSERT INTO candidates
                (name, email, role, experience, resume_name, resume_text)
                VALUES (:name, :email, :role, :experience, :resume_name, :resume_text)
            """),
            {
                "name": name,
                "email": email,
                "role": role,
                "experience": experience,
                "resume_name": resume_name,
                "resume_text": resume_text,
            },
        )


# ==========================================
# GET ALL CANDIDATES
# ==========================================

def get_all_candidates():
    engine = get_engine()
    with engine.connect() as conn:
        rows = conn.execute(
            text("SELECT id, name, email, role, experience, resume_name, resume_text FROM candidates ORDER BY id")
        ).fetchall()
        return [tuple(r) for r in rows]


def get_candidate_by_email(email):
    if not email:
        return None

    engine = get_engine()
    with engine.connect() as conn:
        row = conn.execute(
            text("""
                SELECT name, email, role, experience, resume_name, resume_text
                FROM candidates
                WHERE lower(email) = lower(:email)
                ORDER BY id DESC
                LIMIT 1
            """),
            {"email": email.strip()},
        ).fetchone()
        if row is None:
            return None
        return dict(zip(
            ("name", "email", "role", "experience", "resume_name", "resume_text"),
            row,
        ))


def get_candidate_count():
    engine = get_engine()
    with engine.connect() as conn:
        return int(conn.execute(text("SELECT COUNT(*) FROM candidates")).scalar() or 0)


# ==========================================
# CREATE INTERVIEW SESSION
# ==========================================

def start_interview_session(candidate_email, total_questions=0, owner_email=None):
    engine = get_engine()
    session_id = str(uuid.uuid4())
    with engine.begin() as conn:
        conn.execute(
            text("""
                INSERT INTO interview_sessions
                (session_id, candidate_email, owner_email, total_questions)
                VALUES (:session_id, :candidate_email, :owner_email, :total_questions)
            """),
            {
                "session_id": session_id,
                "candidate_email": candidate_email,
                "owner_email": owner_email,
                "total_questions": int(total_questions or 0),
            },
        )
    return session_id


def get_latest_interview_session(owner_email, candidate_email=None):
    if not owner_email or not str(owner_email).strip():
        return None

    normalized_owner = str(owner_email).strip()
    engine = get_engine()
    order_by = _session_order_clause(engine, alias="")
    with engine.connect() as conn:
        row = conn.execute(
            text(f"""
                SELECT session_id, candidate_email, total_questions, status, state_json
                FROM interview_sessions
                WHERE state_json IS NOT NULL
                  AND owner_email IS NOT NULL
                  AND lower(owner_email) = lower(:owner_email)
                  AND status = 'In Progress'
                ORDER BY {order_by}
                LIMIT 1
            """),
            {"owner_email": normalized_owner},
        ).fetchone()
        if row is None:
            return None
        data = dict(zip(
            ("session_id", "candidate_email", "total_questions", "status", "state_json"),
            row,
        ))
        data["state_json"] = _as_state_json_str(data.get("state_json"))
        return data


def save_interview_session_state(session_id, state):
    if not session_id:
        return

    engine = get_engine()
    serialized = json.dumps(state, ensure_ascii=False)
    stmt = (
        text("""
            UPDATE interview_sessions
            SET state_json = CAST(:state_json AS JSONB)
            WHERE session_id = :session_id
        """)
        if engine.dialect.name == "postgresql"
        else text("""
            UPDATE interview_sessions
            SET state_json = :state_json
            WHERE session_id = :session_id
        """)
    )
    with engine.begin() as conn:
        conn.execute(stmt, {"state_json": serialized, "session_id": session_id})


# ==========================================
# SAVE INTERVIEW RESULT
# ==========================================

def save_interview_result(
    candidate_email,
    question,
    answer,
    evaluation,
    session_id=None,
):
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(
            text("""
                INSERT INTO interview_results
                (candidate_email, question, answer, evaluation, session_id)
                VALUES (:candidate_email, :question, :answer, :evaluation, :session_id)
            """),
            {
                "candidate_email": candidate_email,
                "question": question,
                "answer": answer,
                "evaluation": evaluation,
                "session_id": session_id,
            },
        )


# ==========================================
# COMPLETE INTERVIEW SESSION
# ==========================================

def complete_interview_session(session_id):
    if not session_id:
        return

    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(
            text("""
                UPDATE interview_sessions
                SET status = 'Completed'
                WHERE session_id = :session_id
            """),
            {"session_id": session_id},
        )


# ==========================================
# GET INTERVIEW HISTORY
# ==========================================

def get_interview_history(candidate_email=None, owner_email=None):
    if owner_email is not None and not str(owner_email).strip():
        return []

    engine = get_engine()
    order_by = _session_order_clause(engine, alias="s")
    base_query = """
        SELECT
            s.session_id,
            c.name,
            s.candidate_email,
            c.role,
            s.started_at,
            s.total_questions,
            s.status,
            COALESCE(r_counts.answered_questions, 0) AS answered_questions,
            s.state_json
        FROM interview_sessions s
        LEFT JOIN (
            SELECT c1.email, c1.name, c1.role
            FROM candidates c1
            INNER JOIN (
                SELECT lower(email) AS norm_email, MAX(id) AS max_id
                FROM candidates
                GROUP BY lower(email)
            ) latest ON c1.id = latest.max_id
        ) c
            ON lower(s.candidate_email) = lower(c.email)
        LEFT JOIN (
            SELECT session_id, COUNT(*) AS answered_questions
            FROM interview_results
            WHERE session_id IS NOT NULL
            GROUP BY session_id
        ) r_counts
            ON s.session_id = r_counts.session_id
    """

    with engine.connect() as conn:
        if owner_email is not None:
            rows = conn.execute(
                text(base_query + f"""
                    WHERE s.owner_email IS NOT NULL
                      AND lower(s.owner_email) = lower(:owner_email)
                    ORDER BY {order_by}
                """),
                {"owner_email": str(owner_email).strip()},
            ).fetchall()
        elif candidate_email:
            rows = conn.execute(
                text(base_query + f"""
                    WHERE lower(s.candidate_email) = lower(:candidate_email)
                    ORDER BY {order_by}
                """),
                {"candidate_email": str(candidate_email).strip()},
            ).fetchall()
        else:
            rows = conn.execute(
                text(base_query + f" ORDER BY {order_by}")
            ).fetchall()

    enriched = []
    for row in rows:
        session_id, name, cand_email, cand_role, started_at, total_q, status, answered, state_json = row
        session_role = cand_role
        state = _parse_state_json(state_json)
        profile = state.get("candidate_profile") or {}
        if profile.get("role"):
            session_role = profile["role"]
        if profile.get("name"):
            name = profile["name"]
        enriched.append((
            session_id,
            name,
            cand_email,
            session_role,
            _format_ts(started_at),
            total_q,
            status,
            int(answered or 0),
        ))
    return enriched


def get_session_evaluations(session_id):
    if not session_id:
        return []

    engine = get_engine()
    with engine.connect() as conn:
        rows = conn.execute(
            text("""
                SELECT evaluation
                FROM interview_results
                WHERE session_id = :session_id
                ORDER BY id
            """),
            {"session_id": session_id},
        ).fetchall()
        return [row[0] for row in rows if row[0]]


def get_interview_session_by_id(session_id, owner_email):
    if not session_id or not owner_email or not str(owner_email).strip():
        return None

    engine = get_engine()
    with engine.connect() as conn:
        row = conn.execute(
            text("""
                SELECT session_id, candidate_email, total_questions, status, state_json, started_at
                FROM interview_sessions
                WHERE session_id = :session_id
                  AND owner_email IS NOT NULL
                  AND lower(owner_email) = lower(:owner_email)
                LIMIT 1
            """),
            {"session_id": str(session_id), "owner_email": str(owner_email).strip()},
        ).fetchone()
        if row is None:
            return None
        data = dict(zip(
            ("session_id", "candidate_email", "total_questions", "status", "state_json", "started_at"),
            row,
        ))
        data["state_json"] = _as_state_json_str(data.get("state_json"))
        data["started_at"] = _format_ts(data.get("started_at"))
        return data


def get_saved_interviews(owner_email):
    """Return all In Progress interviews owned by owner_email with parsed metadata."""
    if not owner_email or not str(owner_email).strip():
        return []

    engine = get_engine()
    order_by = _session_order_clause(engine, alias="s")
    with engine.connect() as conn:
        rows = conn.execute(
            text(f"""
                SELECT
                    s.session_id,
                    s.candidate_email,
                    s.started_at,
                    s.total_questions,
                    s.status,
                    s.state_json,
                    c.name,
                    c.role,
                    c.experience,
                    COALESCE(r_counts.db_answered, 0) AS db_answered
                FROM interview_sessions s
                LEFT JOIN (
                    SELECT c1.email, c1.name, c1.role, c1.experience
                    FROM candidates c1
                    INNER JOIN (
                        SELECT lower(email) AS norm_email, MAX(id) AS max_id
                        FROM candidates
                        GROUP BY lower(email)
                    ) latest ON c1.id = latest.max_id
                ) c
                    ON lower(s.candidate_email) = lower(c.email)
                LEFT JOIN (
                    SELECT session_id, COUNT(*) AS db_answered
                    FROM interview_results
                    WHERE session_id IS NOT NULL
                    GROUP BY session_id
                ) r_counts
                    ON s.session_id = r_counts.session_id
                WHERE s.owner_email IS NOT NULL
                  AND lower(s.owner_email) = lower(:owner_email)
                  AND s.status = 'In Progress'
                  AND s.state_json IS NOT NULL
                ORDER BY {order_by}
            """),
            {"owner_email": str(owner_email).strip()},
        ).fetchall()

    saved = []
    for (
        session_id,
        candidate_email,
        started_at,
        total_questions,
        status,
        state_json,
        cand_name,
        cand_role,
        cand_experience,
        db_answered,
    ) in rows:
        state = _parse_state_json(state_json)
        questions_raw = str(state.get("interview_questions") or "")
        question_count = len([q for q in questions_raw.splitlines() if q.strip()]) or int(total_questions or 0)
        if not question_count:
            continue

        profile = state.get("candidate_profile") or {}
        job_role = profile.get("role") or cand_role or "Practice Interview"
        category = profile.get("profession_category") or infer_profession_category(job_role)
        experience = profile.get("experience") or cand_experience or "Not specified"
        state_answers = state.get("answers") or {}
        answered = max(len(state_answers), int(db_answered or 0))
        if question_count > 0:
            answered = min(answered, question_count)
        progress_pct = int(round((answered / question_count) * 100)) if question_count else 0

        started_str = _format_ts(started_at)
        saved.append({
            "session_id": session_id,
            "candidate_email": candidate_email,
            "candidate_name": profile.get("name") or cand_name or "",
            "job_role": job_role,
            "profession_category": category,
            "experience": experience,
            "started_at": started_str,
            "updated_at": state.get("updated_at") or started_str,
            "total_questions": question_count,
            "answered_questions": answered,
            "progress_pct": progress_pct,
            "current_question": int(state.get("current_question", 0)),
            "practice_completed": bool(state.get("practice_completed", False)),
            "use_resume": bool(profile.get("use_resume", True)),
            "difficulty": state.get("interview_difficulty") or "Standard (Experience-matched)",
            "status": status,
        })
    return saved


def delete_interview_session(session_id, owner_email):
    """Safely delete a single owned interview session and its results."""
    if not session_id or not owner_email or not str(owner_email).strip():
        return False

    normalized_owner = str(owner_email).strip()
    engine = get_engine()
    with engine.begin() as conn:
        found = conn.execute(
            text("""
                SELECT session_id
                FROM interview_sessions
                WHERE session_id = :session_id
                  AND owner_email IS NOT NULL
                  AND lower(owner_email) = lower(:owner_email)
                LIMIT 1
            """),
            {"session_id": str(session_id), "owner_email": normalized_owner},
        ).fetchone()
        if found is None:
            return False

        conn.execute(
            text("DELETE FROM interview_results WHERE session_id = :session_id"),
            {"session_id": str(session_id)},
        )
        res = conn.execute(
            text("""
                DELETE FROM interview_sessions
                WHERE session_id = :session_id
                  AND owner_email IS NOT NULL
                  AND lower(owner_email) = lower(:owner_email)
            """),
            {"session_id": str(session_id), "owner_email": normalized_owner},
        )
        return (res.rowcount or 0) > 0


def get_session_details(session_id, owner_email=None):
    if not session_id:
        return []
    if owner_email is not None and not str(owner_email).strip():
        return []

    engine = get_engine()
    with engine.connect() as conn:
        if owner_email is not None:
            rows = conn.execute(
                text("""
                    SELECT r.question, r.answer, r.evaluation, r.created_at
                    FROM interview_results r
                    INNER JOIN interview_sessions s
                        ON s.session_id = r.session_id
                    WHERE r.session_id = :session_id
                      AND s.owner_email IS NOT NULL
                      AND lower(s.owner_email) = lower(:owner_email)
                    ORDER BY r.id
                """),
                {"session_id": session_id, "owner_email": str(owner_email).strip()},
            ).fetchall()
        else:
            rows = conn.execute(
                text("""
                    SELECT question, answer, evaluation, created_at
                    FROM interview_results
                    WHERE session_id = :session_id
                    ORDER BY id
                """),
                {"session_id": session_id},
            ).fetchall()
        return [(q, a, e, _format_ts(ts) if ts is not None else None) for q, a, e, ts in rows]


def get_saved_resume_by_email(email):
    """Return the latest non-empty uploaded resume for the authenticated user."""
    normalized_email = str(email or "").strip()
    if not normalized_email:
        return None

    engine = get_engine()
    order_by = _session_order_clause(engine, alias="")
    with engine.connect() as conn:
        row = conn.execute(
            text("""
                SELECT resume_name, resume_text
                FROM candidates
                WHERE lower(trim(email)) = lower(:email)
                  AND trim(COALESCE(resume_text, '')) != ''
                  AND lower(trim(COALESCE(resume_name, ''))) != 'no resume provided'
                ORDER BY id DESC
                LIMIT 1
            """),
            {"email": normalized_email},
        ).fetchone()
        if row and str(row[1] or "").strip():
            return {
                "resume_name": (row[0] or "Saved Resume.pdf").strip(),
                "resume_text": str(row[1]).strip(),
            }

        session_rows = conn.execute(
            text(f"""
                SELECT state_json
                FROM interview_sessions
                WHERE owner_email IS NOT NULL
                  AND lower(trim(owner_email)) = lower(:email)
                  AND state_json IS NOT NULL
                ORDER BY {order_by}
                LIMIT 20
            """),
            {"email": normalized_email},
        ).fetchall()

        for (raw_state,) in session_rows:
            state_data = _parse_state_json(raw_state)
            profile = state_data.get("candidate_profile") if isinstance(state_data, dict) else None
            if not isinstance(profile, dict):
                continue
            resume_text = str(profile.get("resume_text") or "").strip()
            resume_name = str(profile.get("resume_name") or "").strip()
            if resume_text and resume_name.casefold() != "no resume provided":
                return {
                    "resume_name": resume_name or "Saved Resume.pdf",
                    "resume_text": resume_text,
                }
        return None


def get_user_interview_history(owner_email):
    """Return enriched interview history records scoped strictly to owner_email."""
    normalized_email = str(owner_email or "").strip()
    if not normalized_email:
        return []

    from interview_agent import extract_score, is_ai_error
    from profession_catalog import format_experience_years, infer_profession_category

    engine = get_engine()
    order_by = _session_order_clause(engine, alias="s")
    with engine.connect() as conn:
        session_rows = conn.execute(
            text(f"""
                SELECT s.session_id,
                       s.candidate_email,
                       s.started_at,
                       s.total_questions,
                       s.status,
                       s.state_json,
                       c.name,
                       c.role,
                       c.experience
                FROM interview_sessions s
                LEFT JOIN (
                    SELECT c1.email, c1.name, c1.role, c1.experience
                    FROM candidates c1
                    INNER JOIN (
                        SELECT lower(trim(email)) AS norm_email, MAX(id) AS max_id
                        FROM candidates
                        GROUP BY lower(trim(email))
                    ) latest ON c1.id = latest.max_id
                ) c ON lower(trim(s.candidate_email)) = lower(trim(c.email))
                WHERE s.owner_email IS NOT NULL
                  AND lower(trim(s.owner_email)) = lower(:email)
                ORDER BY {order_by}
            """),
            {"email": normalized_email},
        ).fetchall()

        result_rows = conn.execute(
            text("""
                SELECT r.session_id, r.question, r.answer, r.evaluation
                FROM interview_results r
                INNER JOIN interview_sessions s
                    ON s.session_id = r.session_id
                WHERE s.owner_email IS NOT NULL
                  AND lower(trim(s.owner_email)) = lower(:email)
                ORDER BY r.id
            """),
            {"email": normalized_email},
        ).fetchall()

    result_map = {}
    for sess_id, question, answer, evaluation in result_rows:
        result_map.setdefault(sess_id, []).append(
            (question or "", answer or "", evaluation or "")
        )

    records = []
    for (
        session_id,
        _cand_email,
        started_at,
        db_total_questions,
        status,
        raw_state,
        cand_name,
        cand_role,
        cand_exp,
    ) in session_rows:
        state_data = _parse_state_json(raw_state)
        profile = state_data.get("candidate_profile") if isinstance(state_data.get("candidate_profile"), dict) else {}
        raw_questions = state_data.get("interview_questions")
        if isinstance(raw_questions, str):
            questions = [q.strip() for q in raw_questions.splitlines() if q.strip()]
        elif isinstance(raw_questions, list):
            questions = [str(q).strip() for q in raw_questions if str(q).strip()]
        elif isinstance(state_data.get("questions"), list):
            questions = [str(q).strip() for q in state_data["questions"] if str(q).strip()]
        else:
            questions = []

        state_answers = state_data.get("answers") if isinstance(state_data.get("answers"), dict) else {}
        state_evals = state_data.get("evaluations") if isinstance(state_data.get("evaluations"), dict) else {}
        db_results = result_map.get(session_id, [])

        effective_items = []
        if db_results:
            for q_text, a_text, eval_text in db_results:
                effective_items.append({"question": q_text, "answer": a_text, "evaluation": eval_text})
        elif state_answers:
            for k_str in sorted(state_answers.keys(), key=lambda x: int(x) if str(x).isdigit() else 999):
                a_text = str(state_answers.get(k_str) or "")
                eval_text = str(state_evals.get(k_str, state_evals.get(str(k_str), "")) or "")
                effective_items.append({"question": "", "answer": a_text, "evaluation": eval_text})

        answered_count = 0
        question_scores = []
        for item in effective_items:
            ans = str(item.get("answer") or "").strip()
            ev = str(item.get("evaluation") or "").strip()
            is_skipped = ans.startswith("[Unanswered") or "not answered by candidate" in ev.lower()
            if ans and not is_skipped:
                answered_count += 1
            if ev and not is_ai_error(ev) and not is_skipped:
                score = extract_score(ev)
                if score is not None:
                    question_scores.append(float(score))

        current_q_index = state_data.get("current_question", 0) or 0
        total_questions = len(questions) or int(db_total_questions or 0) or max(len(effective_items), answered_count, int(current_q_index))
        if total_questions > 0:
            completion_pct = min(100, int(round((answered_count / total_questions) * 100)))
        else:
            completion_pct = 100 if status == "Completed" else 0

        avg_score = round(sum(question_scores) / len(question_scores), 1) if question_scores else None
        best_q_score = round(max(question_scores), 1) if question_scores else None

        role_name = profile.get("role") or cand_role or "General Interview"
        category = (
            state_data.get("profession_category")
            or profile.get("profession_category")
            or infer_profession_category(role_name)
        )
        raw_exp = (
            profile.get("experience")
            if profile.get("experience") not in (None, "")
            else (cand_exp if cand_exp not in (None, "") else 0)
        )
        exp_display = format_experience_years(raw_exp)
        interview_mode = str(
            state_data.get("interview_mode")
            or profile.get("interview_mode")
            or ("With Resume" if str(profile.get("resume_text") or "").strip() else "Without Resume")
        )
        resume_name = str(profile.get("resume_name") or "").strip()
        if not resume_name or resume_name.casefold() == "no resume provided":
            resume_name = "None (Resume-Free)"
        final_analysis = str(state_data.get("final_interview_analysis") or "").strip()
        has_overall_analysis = bool(final_analysis and not is_ai_error(final_analysis))
        started_str = _format_ts(started_at)

        records.append({
            "session_id": session_id,
            "candidate_name": profile.get("name") or cand_name or "Candidate",
            "role": role_name,
            "profession_category": category,
            "experience": exp_display,
            "difficulty": state_data.get("interview_difficulty") or state_data.get("difficulty") or profile.get("difficulty") or "Standard (Experience-matched)",
            "interview_mode": interview_mode,
            "resume_name": resume_name,
            "status": status or "In Progress",
            "created_at": started_str,
            "updated_at": started_str,
            "total_questions": total_questions,
            "answered_count": answered_count,
            "completion_pct": completion_pct,
            "question_scores": question_scores,
            "average_score": avg_score,
            "best_question_score": best_q_score,
            "has_overall_analysis": has_overall_analysis,
        })

    return records


def get_user_dashboard_metrics(owner_email):
    """Compute real authenticated dashboard statistics without fabricated metrics."""
    records = get_user_interview_history(owner_email)
    completed = [r for r in records if r["status"] == "Completed"]
    in_progress = [r for r in records if r["status"] == "In Progress"]
    scored = [r for r in records if r["average_score"] is not None]

    avg_score = (
        round(sum(r["average_score"] for r in scored) / len(scored), 1)
        if scored
        else None
    )
    best_score = (
        round(max(r["average_score"] for r in scored), 1)
        if scored
        else None
    )
    latest_score = scored[0]["average_score"] if scored else None
    total_answered = sum(r["answered_count"] for r in records)

    trend = []
    for idx, rec in enumerate(reversed(scored), start=1):
        date_short = str(rec.get("created_at") or "")[:10]
        trend.append({
            "index": idx,
            "label": f"#{idx} {rec['role'][:18]}",
            "role": rec["role"],
            "date": date_short,
            "score": rec["average_score"],
            "session_id": rec["session_id"],
        })

    return {
        "total_sessions": len(records),
        "completed_count": len(completed),
        "in_progress_count": len(in_progress),
        "evaluated_count": len(scored),
        "total_questions_answered": total_answered,
        "average_score": avg_score,
        "best_score": best_score,
        "latest_score": latest_score,
        "score_trend": trend,
        "recent_completed": completed[:4],
        "recent_sessions": records[:5],
    }
