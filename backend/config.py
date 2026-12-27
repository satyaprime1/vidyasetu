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
    MAX_SYNC_EVENT_RETRIES = int(
        os.environ.get("MAX_SYNC_EVENT_RETRIES", "3")
    )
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
    AI_MAX_CONCURRENT_REQUESTS = int(
        os.environ.get("AI_MAX_CONCURRENT_REQUESTS", "4")
    )
    AI_MAX_RETRIES = int(os.environ.get("AI_MAX_RETRIES", "1"))
    AI_CIRCUIT_BREAKER_THRESHOLD = int(
        os.environ.get("AI_CIRCUIT_BREAKER_THRESHOLD", "3")
    )
    AI_CIRCUIT_BREAKER_COOLDOWN_SECONDS = float(
        os.environ.get("AI_CIRCUIT_BREAKER_COOLDOWN_SECONDS", "30.0")
    )
    DEFAULT_ACTIVITY_PAGE_SIZE = int(
        os.environ.get("DEFAULT_ACTIVITY_PAGE_SIZE", "20")
    )
    MAX_ACTIVITY_PAGE_SIZE = int(os.environ.get("MAX_ACTIVITY_PAGE_SIZE", "100"))
    MAX_CONTENT_LENGTH = int(
        os.environ.get("MAX_CONTENT_LENGTH", str(2 * 1024 * 1024))
    )
    LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")
    RATE_LIMIT_ENABLED = (
        os.environ.get("RATE_LIMIT_ENABLED", "true").lower() == "true"
    )
    AI_RATE_LIMIT_PER_MINUTE = int(
        os.environ.get("AI_RATE_LIMIT_PER_MINUTE", "30")
    )
    QUIZ_RATE_LIMIT_PER_MINUTE = int(
        os.environ.get("QUIZ_RATE_LIMIT_PER_MINUTE", "60")
    )
    BACKUP_FORMAT_VERSION = "1.0"
    SCHEMA_VERSION = "3.2"
    SUPPORTED_BACKUP_VERSIONS = frozenset({"1.0"})
    SUPPORTED_SCHEMA_VERSIONS = frozenset({"3.2"})
    PORTABILITY_FORMAT_VERSION = "1.0"
    SUPPORTED_PORTABILITY_VERSIONS = frozenset({"1.0"})
    MAX_PORTABILITY_EXPORT_BYTES = int(
        os.environ.get("MAX_PORTABILITY_EXPORT_BYTES", str(10 * 1024 * 1024))
    )
    MANAGED_BACKUP_DIR = os.environ.get(
        "MANAGED_BACKUP_DIR", str(BASE_DIR / "backups")
    )
    BACKUP_RETENTION_MAX_COUNT = int(
        os.environ.get("BACKUP_RETENTION_MAX_COUNT", "10")
    )
    BACKUP_RETENTION_MAX_AGE_DAYS = int(
        os.environ.get("BACKUP_RETENTION_MAX_AGE_DAYS", "30")
    )
    APP_ENV = os.environ.get("APP_ENV", os.environ.get("FLASK_ENV", "development")).lower()
    AUTH_REQUIRED = os.environ.get("AUTH_REQUIRED", "true").lower() == "true"
    AUTH_ALLOW_LEGACY_DEV_MODE = (
        os.environ.get("AUTH_ALLOW_LEGACY_DEV_MODE", "false").lower() == "true"
    )
    ACCESS_TOKEN_TTL_SECONDS = int(
        os.environ.get("ACCESS_TOKEN_TTL_SECONDS", "900")
    )
    REFRESH_TOKEN_TTL_SECONDS = int(
        os.environ.get("REFRESH_TOKEN_TTL_SECONDS", str(7 * 24 * 3600))
    )
    ENROLLMENT_TOKEN_TTL_HOURS = int(
        os.environ.get("ENROLLMENT_TOKEN_TTL_HOURS", "24")
    )
    AUTH_LOGIN_RATE_LIMIT_PER_MINUTE = int(
        os.environ.get("AUTH_LOGIN_RATE_LIMIT_PER_MINUTE", "10")
    )
    AUTH_ENROLL_RATE_LIMIT_PER_MINUTE = int(
        os.environ.get("AUTH_ENROLL_RATE_LIMIT_PER_MINUTE", "10")
    )
    AUTH_MAX_FAILED_LOGINS = int(
        os.environ.get("AUTH_MAX_FAILED_LOGINS", "5")
    )
    AUTH_LOCKOUT_SECONDS = int(
        os.environ.get("AUTH_LOCKOUT_SECONDS", "300")
    )
    INTERNAL_SERVICE_API_KEY = os.environ.get("INTERNAL_SERVICE_API_KEY", "")
    STUDY_SESSION_MIN_MINUTES = int(
        os.environ.get("STUDY_SESSION_MIN_MINUTES", "5")
    )
    STUDY_SESSION_MAX_MINUTES = int(
        os.environ.get("STUDY_SESSION_MAX_MINUTES", "480")
    )
    STUDY_REMINDER_LEAD_MINUTES = int(
        os.environ.get("STUDY_REMINDER_LEAD_MINUTES", "30")
    )
    RISK_INACTIVITY_DAYS = int(os.environ.get("RISK_INACTIVITY_DAYS", "14"))
    RISK_DECLINING_QUIZ_DROP = float(
        os.environ.get("RISK_DECLINING_QUIZ_DROP", "15.0")
    )
    RISK_LOW_COMPLETION_PERCENT = float(
        os.environ.get("RISK_LOW_COMPLETION_PERCENT", "40.0")
    )
    RISK_MIN_QUIZ_ATTEMPTS_FOR_TREND = int(
        os.environ.get("RISK_MIN_QUIZ_ATTEMPTS_FOR_TREND", "3")
    )
    RISK_HIGH_REVISION_COUNT = int(
        os.environ.get("RISK_HIGH_REVISION_COUNT", "3")
    )
    RISK_ACTIVITY_DROP_RATIO = float(
        os.environ.get("RISK_ACTIVITY_DROP_RATIO", "0.5")
    )
    INSIGHTS_CACHE_TTL_SECONDS = float(
        os.environ.get("INSIGHTS_CACHE_TTL_SECONDS", "15.0")
    )
    CSV_EXPORT_MAX_ROWS = int(os.environ.get("CSV_EXPORT_MAX_ROWS", "5000"))
    CORS_ORIGINS = [
        origin.strip()
        for origin in os.environ.get(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5176,http://127.0.0.1:5176",
        ).split(",")
        if origin.strip()
    ]
