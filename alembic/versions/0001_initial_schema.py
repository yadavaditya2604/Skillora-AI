"""Initial six-table Skillora schema for PostgreSQL and SQLite compatibility.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-10
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "user_accounts",
        sa.Column("email", sa.Text(), nullable=False),
        sa.Column("full_name", sa.Text(), nullable=False),
        sa.Column("salt", sa.Text(), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=True,
        ),
        sa.PrimaryKeyConstraint("email"),
    )

    op.create_table(
        "login_sessions",
        sa.Column("token_hash", sa.Text(), nullable=False),
        sa.Column("email", sa.Text(), nullable=False),
        sa.Column("expires_at", sa.BigInteger(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=True,
        ),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["email"], ["user_accounts.email"]),
        sa.PrimaryKeyConstraint("token_hash"),
    )
    op.create_index("ix_login_sessions_email", "login_sessions", ["email"], unique=False)

    op.create_table(
        "candidates",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), autoincrement=True, nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("email", sa.Text(), nullable=False),
        sa.Column("role", sa.Text(), nullable=True),
        sa.Column("experience", sa.Text(), nullable=True),
        sa.Column("resume_name", sa.Text(), nullable=True),
        sa.Column("resume_text", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_candidates_email", "candidates", ["email"], unique=False)

    # Note: candidates.email is intentionally non-unique (profile snapshots), so
    # interview_sessions omits the legacy unenforced SQLite FK to candidates(email)
    # and preserves nullable owner_email for pre-ownership legacy sessions.
    op.create_table(
        "interview_sessions",
        sa.Column("session_id", sa.Text(), nullable=False),
        sa.Column("candidate_email", sa.Text(), nullable=False),
        sa.Column("owner_email", sa.Text(), nullable=True),
        sa.Column(
            "started_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=True,
        ),
        sa.Column("total_questions", sa.Integer(), server_default=sa.text("0"), nullable=True),
        sa.Column("status", sa.Text(), server_default=sa.text("'In Progress'"), nullable=True),
        sa.Column(
            "state_json",
            sa.Text().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql"),
            nullable=True,
        ),
        sa.PrimaryKeyConstraint("session_id"),
    )
    op.create_index("ix_interview_sessions_owner_email", "interview_sessions", ["owner_email"], unique=False)
    op.create_index("ix_interview_sessions_candidate_email", "interview_sessions", ["candidate_email"], unique=False)

    # Note: session_id stays nullable to preserve legacy rows created before session_id existed,
    # and does not enable ON DELETE CASCADE to match application explicit delete behavior.
    op.create_table(
        "interview_results",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), autoincrement=True, nullable=False),
        sa.Column("candidate_email", sa.Text(), nullable=False),
        sa.Column("question", sa.Text(), nullable=True),
        sa.Column("answer", sa.Text(), nullable=True),
        sa.Column("evaluation", sa.Text(), nullable=True),
        sa.Column("session_id", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=True,
        ),
        sa.ForeignKeyConstraint(["session_id"], ["interview_sessions.session_id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_interview_results_session_id", "interview_results", ["session_id"], unique=False)

    op.create_table(
        "contact_messages",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), autoincrement=True, nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("email", sa.Text(), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=True,
        ),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("contact_messages")
    op.drop_index("ix_interview_results_session_id", table_name="interview_results")
    op.drop_table("interview_results")
    op.drop_index("ix_interview_sessions_candidate_email", table_name="interview_sessions")
    op.drop_index("ix_interview_sessions_owner_email", table_name="interview_sessions")
    op.drop_table("interview_sessions")
    op.drop_index("ix_candidates_email", table_name="candidates")
    op.drop_table("candidates")
    op.drop_index("ix_login_sessions_email", table_name="login_sessions")
    op.drop_table("login_sessions")
    op.drop_table("user_accounts")
