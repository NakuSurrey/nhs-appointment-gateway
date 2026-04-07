"""
Alembic environment configuration.
This file tells Alembic how to connect to the database and which models to track.

The flow:
    Step 1 → Alembic reads this file when you run any migration command
    Step 2 → it loads the database URL from our config.py (not hardcoded)
    Step 3 → it imports Base.metadata which contains all our table definitions
    Step 4 → it compares the current database state to our models
    Step 5 → it generates a migration script with the differences
"""

import sys
from pathlib import Path

# making sure Python can find the app package when running inside Docker
# without this, alembic cannot import app.database or app.models
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context

# importing our project's database Base — this is where all models are registered
from app.database import Base
from app.config import get_settings

# importing all models so they register with Base.metadata
# without these imports, Alembic would not know the tables exist
from app.models import Patient, Clinic, Staff, Appointment, AuditLog  # noqa: F401

# loading alembic.ini's logging configuration
config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# overriding the database URL from alembic.ini with the one from our .env file
# this way the real connection string lives in .env, not in alembic.ini
settings = get_settings()
config.set_main_option("sqlalchemy.url", settings.database_url)

# telling Alembic to track all tables defined in our models
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """
    Running migrations in 'offline' mode.
    This generates SQL scripts without actually connecting to the database.
    Useful for reviewing what changes will be made before applying them.
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """
    Running migrations in 'online' mode.
    This connects to the database and applies changes directly.
    """
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
        )

        with context.begin_transaction():
            context.run_migrations()


# detecting which mode to run — online or offline
if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
