"""
config.py
---------
All app settings live here. Secrets are read from the .env file
so they never get pushed to GitHub.
"""

import os
from datetime import timedelta

from dotenv import load_dotenv

# Reads the .env file sitting next to app.py and loads its values
# into os.environ. Must run BEFORE we call os.getenv().
load_dotenv()


def _normalize_db_url(url: str) -> str:
    """
    Fix small differences between database providers.

    - Render/Supabase sometimes give 'postgres://'
      but SQLAlchemy 2.x only understands 'postgresql://'.
    - If nothing is set we fall back to SQLite so the project
      still runs even before MySQL is installed (great for beginners).
    """
    if not url:
        return "sqlite:///hospital_dev.db"

    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)

    return url


class Config:
    # ---------- Flask ----------
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-me")

    # ---------- Database ----------
    SQLALCHEMY_DATABASE_URI = _normalize_db_url(os.getenv("DATABASE_URL"))
    SQLALCHEMY_TRACK_MODIFICATIONS = False  # turns off a noisy warning
    SQLALCHEMY_ENGINE_OPTIONS = {
        # Reconnects automatically if the DB drops the connection
        # (very common on free cloud DBs like Supabase).
        "pool_pre_ping": True,
        "pool_recycle": 280,
    }

    # ---------- JWT ----------
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-jwt-secret-change-me")

    # Token lifetime. We read a number (seconds) from .env and convert
    # it to a Python timedelta, which is what Flask-JWT-Extended wants.
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        seconds=int(os.getenv("JWT_ACCESS_TOKEN_EXPIRES", "3600"))
    )

    # Where is the token expected to arrive? "headers" is the default
    # and matches how Postman / fetch() send it: Authorization: Bearer <token>
    JWT_TOKEN_LOCATION = ["headers"]