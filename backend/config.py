"""Application configuration for the VidyaSetu Flask backend."""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Base configuration loaded from environment variables with safe defaults."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "vidyasetu-round1-dev-secret")
    DEBUG = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    HOST = os.environ.get("FLASK_HOST", "127.0.0.1")
    PORT = int(os.environ.get("FLASK_PORT", "5000"))
    DATABASE_PATH = os.environ.get("DATABASE_PATH", str(BASE_DIR / "vidyasetu.db"))
    REVISION_SCORE_THRESHOLD = float(
        os.environ.get("REVISION_SCORE_THRESHOLD", "60.0")
    )
    DEFAULT_PAGE_SIZE = int(os.environ.get("DEFAULT_PAGE_SIZE", "10"))
    MAX_PAGE_SIZE = int(os.environ.get("MAX_PAGE_SIZE", "50"))
    MAX_SYNC_BATCH_SIZE = int(os.environ.get("MAX_SYNC_BATCH_SIZE", "1000"))
    DEFAULT_LESSON_SYNC_LIMIT = int(
        os.environ.get("DEFAULT_LESSON_SYNC_LIMIT", "100")
    )
    MAX_LESSON_SYNC_LIMIT = int(
        os.environ.get("MAX_LESSON_SYNC_LIMIT", "500")
    )
    SQLITE_TIMEOUT_SECONDS = float(
        os.environ.get("SQLITE_TIMEOUT_SECONDS", "30.0")
    )
    AI_PROVIDER_TIMEOUT_SECONDS = float(
        os.environ.get("AI_PROVIDER_TIMEOUT_SECONDS", "15.0")
    )
    CORS_ORIGINS = [
        origin.strip()
        for origin in os.environ.get(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if origin.strip()
    ]
