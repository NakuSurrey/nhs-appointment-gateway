"""
Setting up the database connection and session factory.
Every file that needs to talk to the database imports from here.

The flow:
    config.py provides the DATABASE_URL
        ↓
    create_engine() opens a connection pool to PostgreSQL
        ↓
    SessionLocal() gives each request its own database session
        ↓
    get_db() is a dependency that FastAPI injects into route functions
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from app.config import get_settings

# loading the database URL from the settings object
settings = get_settings()

# creating the engine — this is the actual connection pool to PostgreSQL
# pool_pre_ping=True means SQLAlchemy checks if a connection is alive before using it
# this prevents errors from stale connections that the database has closed
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
)

# creating a session factory — calling SessionLocal() gives a new database session
# autocommit=False means changes are not saved until we explicitly call commit()
# autoflush=False means SQLAlchemy does not send SQL to the database until we ask it to
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


class Base(DeclarativeBase):
    """
    Every database model (table) inherits from this class.
    SQLAlchemy uses this to track which tables exist and how they are structured.
    When we run migrations, Alembic reads Base.metadata to know what tables to create.
    """
    pass


def get_db():
    """
    A dependency function that FastAPI calls before each request.
    It opens a database session, gives it to the route function,
    and closes it after the request is done — even if an error happens.

    The flow:
        Step 1 → create a new session (db = SessionLocal())
        Step 2 → yield it to the route function (the route uses it to query data)
        Step 3 → close it in the finally block (frees the connection back to the pool)
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
