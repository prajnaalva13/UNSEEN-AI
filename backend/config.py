"""UNSEEN AI application configuration."""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY")
    DEBUG = os.getenv("FLASK_DEBUG", "0") == "1"
    APP_MODE = os.getenv("APP_MODE", "mock")
    DATABASE_PATH = str(
        BASE_DIR / os.getenv(
            "DATABASE_PATH",
            "instance/unseen_ai.db"
        )
    )
    MAX_CONTENT_LENGTH = 1024 * 1024
    JSON_SORT_KEYS = False


    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = (
        os.getenv("SESSION_COOKIE_SECURE", "0") == "1"
    )
    PERMANENT_SESSION_LIFETIME = 30 * 24 * 60 * 60


    ENABLE_HSTS = (
        os.getenv("ENABLE_HSTS", "0") == "1"
    )

    ENABLE_MEMBER1_ENGINE = (
        os.getenv("ENABLE_MEMBER1_ENGINE", "0") == "1"
    )
