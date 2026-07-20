"""Alembic environment. Runs the versioned raw-SQL migrations in
../postgres via op.execute() revisions.

Uses a synchronous psycopg2 connection (multi-statement SQL scripts are not
executable through asyncpg's prepared-statement protocol); the application
itself keeps using asyncpg. The DSN comes from config/settings.py.
"""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine

from config.settings import get_settings
from infrastructure.database.postgres.base import Base
import infrastructure.database.postgres.models  # noqa: F401  (populate metadata)

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _sync_url() -> str:
    return get_settings().postgres_dsn.replace("+asyncpg", "+psycopg2")


def run_migrations_offline() -> None:
    context.configure(
        url=_sync_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = create_engine(_sync_url(), pool_pre_ping=True)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
