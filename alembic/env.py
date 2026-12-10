from logging.config import fileConfig
import os
from pathlib import Path
import sys

from alembic import context
from dotenv import load_dotenv
from sqlalchemy import engine_from_config, pool

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(PROJECT_ROOT / ".env")

import database

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = database.metadata


def _resolve_migration_url():
    x_args = context.get_x_argument(as_dictionary=True)
    raw = (
        x_args.get("url")
        or os.getenv("DIRECT_DATABASE_URL")
        or os.getenv("DATABASE_URL")
        or ""
    ).strip()
    if raw:
        return database.normalize_database_url(raw)
    return ""


def run_migrations_offline() -> None:
    """Emit SQL DDL offline (defaults to PostgreSQL syntax when no URL is configured)."""
    url = _resolve_migration_url() or "postgresql+psycopg://localhost/skillora"
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations against DIRECT_DATABASE_URL / DATABASE_URL or `-x url=...`."""
    url = _resolve_migration_url()
    if not url:
        raise RuntimeError(
            "No migration URL configured. Set DIRECT_DATABASE_URL or DATABASE_URL in .env "
            "(or pass `-x url=...`) before running Alembic online migrations. "
            "Never run migrations against the untouched SQLite file."
        )

    section = config.get_section(config.config_ini_section, {})
    section["sqlalchemy.url"] = url
    connectable = engine_from_config(
        section,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
