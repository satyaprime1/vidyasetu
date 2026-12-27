"""Environment-based configuration for the VidyaSetu AI assistant."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env", override=False)

_PLACEHOLDER_KEYS = {
    "",
    "your_api_key_here",
    "your_gemini_api_key_here",
    "changeme",
}


def _parse_float(value: str | None, default: float) -> float:
    if not value:
        return default
    try:
        parsed = float(value.strip())
        return parsed if parsed > 0 else default
    except ValueError:
        return default


def _parse_int(value: str | None, default: int) -> int:
    if not value:
        return default
    try:
        parsed = int(value.strip())
        return parsed if parsed > 0 else default
    except ValueError:
        return default


@dataclass(frozen=True)
class AIConfig:
    """Configuration values for Google Gemini / Groq integration and local caching."""

    api_key: str | None
    model_name: str = "gemini-2.5-flash"
    timeout_seconds: float = 15.0
    temperature: float = 0.4
    max_output_tokens: int = 1024
    cache_path: str | None = None
    groq_api_key: str | None = None
    groq_model_name: str = "llama-3.3-70b-versatile"

    def is_configured(self) -> bool:
        """Return True when a non-placeholder GEMINI_API_KEY is present."""

        if not self.api_key:
            return False
        return self.api_key.strip().lower() not in _PLACEHOLDER_KEYS

    def is_groq_configured(self) -> bool:
        """Return True when a non-placeholder GROQ_API_KEY is present."""

        if not self.groq_api_key:
            return False
        return self.groq_api_key.strip().lower() not in _PLACEHOLDER_KEYS

    def safe_summary(self) -> dict[str, object]:
        """Return non-sensitive configuration metadata (never exposes api_key)."""

        return {
            "configured": self.is_configured(),
            "groq_configured": self.is_groq_configured(),
            "model_name": self.model_name,
            "groq_model_name": self.groq_model_name,
            "timeout_seconds": self.timeout_seconds,
            "temperature": self.temperature,
            "max_output_tokens": self.max_output_tokens,
            "cache_enabled": self.cache_path is not None,
        }


def get_ai_config() -> AIConfig:
    """Load AI configuration from environment variables."""

    default_cache = str(PROJECT_ROOT / "ai" / ".cache" / "responses.json")
    raw_cache = os.getenv("AI_CACHE_PATH", default_cache).strip()
    cache_path = None if raw_cache.lower() in {"none", "off", "disabled"} else raw_cache

    return AIConfig(
        api_key=os.getenv("GEMINI_API_KEY"),
        model_name=os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash",
        timeout_seconds=_parse_float(os.getenv("GEMINI_TIMEOUT_SECONDS"), 15.0),
        temperature=_parse_float(os.getenv("GEMINI_TEMPERATURE"), 0.4),
        max_output_tokens=_parse_int(os.getenv("GEMINI_MAX_OUTPUT_TOKENS"), 1024),
        cache_path=cache_path,
        groq_api_key=os.getenv("GROQ_API_KEY"),
        groq_model_name=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip() or "llama-3.3-70b-versatile",
    )
