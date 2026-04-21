"""
Loading all environment variables from the .env file into a single Settings object.
Every other file in the project imports from here — so secrets are managed in one place.
"""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """
    Each field below maps to one line in the .env file.
    pydantic-settings reads the .env file automatically and fills these in.
    If a value is missing from .env, the default value here is used instead.
    """

    # connection string that tells SQLAlchemy where the database lives
    # Rule 4 — runtime uses nhs_app (least-privilege) — no DDL, no superuser
    database_url: str = "postgresql://nhs_app:nhs_app@localhost:5432/nhs_appointments"

    # admin connection string — only for migrations or emergency schema work
    # the running app must NEVER use this — it is loaded here only so pydantic does not
    # reject ADMIN_DATABASE_URL as an unknown field when someone sets it in .env
    admin_database_url: str = "postgresql://postgres:postgres@localhost:5432/nhs_appointments"

    # secret key used to sign and verify JWT tokens — must be kept private
    secret_key: str = "dev-secret-key-change-in-production-abc123xyz"

    # how long a JWT token stays valid before the user must log in again
    access_token_expire_minutes: int = 30

    # current environment — controls debug mode and logging level
    app_env: str = "development"

    # port number the FastAPI server listens on
    api_port: int = 8000

    class Config:
        # telling pydantic-settings to look for a file called .env in the project root
        env_file = ".env"
        # making field names case-insensitive — DATABASE_URL in .env maps to database_url here
        case_sensitive = False
        # ignore any env var that is not declared as a field above.
        # POSTGRES_PASSWORD and NHS_APP_PASSWORD live in .env only for docker-compose
        # substitution and for the db init script — the app itself never reads them.
        # without this line pydantic raises "extra_forbidden" and the api crashes on boot.
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    """
    Creating the Settings object once and caching it.
    lru_cache means this function runs only on the first call.
    Every call after that returns the same cached object — no repeated file reads.
    """
    return Settings()
