"""Standardized response formatting and safe error classification for VidyaSetu AI."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class AIResponse:
    """Standardized JSON response contract for backend and frontend integration."""

    success: bool
    source: str  # "gemini" | "local_cache" | "local_content" | "predefined" | "none"
    language: str
    response_type: str
    response: str
    error: dict[str, Any] | None = None
    is_generative: bool = False
    requires_internet: bool = False
    model: str = "offline-local"
    context_mode: str = "general"  # "lesson_based" | "general"
    structured_data: Any | None = None
    latency_ms: float | None = None

    def to_dict(self) -> dict[str, Any]:
        """Serialize response to a JSON-compatible dictionary."""

        payload: dict[str, Any] = {
            "success": self.success,
            "source": self.source,
            "language": self.language,
            "response_type": self.response_type,
            "response": self.response,
            "error": self.error,
            "is_generative": self.is_generative,
            "requires_internet": self.requires_internet,
            "model": self.model,
            "context_mode": self.context_mode,
        }
        if self.structured_data is not None:
            payload["structured_data"] = self.structured_data
        if self.latency_ms is not None:
            payload["latency_ms"] = self.latency_ms
        return payload


def build_success_response(
    *,
    source: str,
    language: str,
    response_type: str,
    response: str,
    model: str,
    context_mode: str = "general",
    structured_data: Any | None = None,
) -> AIResponse:
    """Create a successful AIResponse with honest generative attribution."""

    return AIResponse(
        success=True,
        source=source,
        language=language,
        response_type=response_type,
        response=response,
        error=None,
        is_generative=(source == "gemini"),
        requires_internet=False,
        model=model,
        context_mode=context_mode,
        structured_data=structured_data,
    )


def build_error_response(
    *,
    code: str,
    message: str,
    language: str,
    response_type: str,
    model: str,
    offline_fallback: bool = True,
    requires_internet: bool = False,
    context_mode: str = "general",
) -> AIResponse:
    """Create a safe, structured error AIResponse without leaking internal details."""

    return AIResponse(
        success=False,
        source="none",
        language=language,
        response_type=response_type,
        response="",
        error={
            "code": code,
            "message": message,
            "offline_fallback": offline_fallback,
        },
        is_generative=False,
        requires_internet=requires_internet,
        model=model,
        context_mode=context_mode,
    )


def classify_gemini_exception(exc: Exception) -> tuple[str, str]:
    """Map SDK, quota, timeout, and network exceptions to stable error codes."""

    name = type(exc).__name__.lower()
    text = str(exc).lower()

    if isinstance(exc, TimeoutError) or "timeout" in name or "timed out" in text:
        return "API_TIMEOUT", "The AI service took too long to respond. Please try again."

    if any(token in text for token in ("429", "quota", "rate limit", "resource_exhausted")):
        return "QUOTA_EXCEEDED", "AI service quota or rate limit was reached. Please try again later."

    if isinstance(exc, ConnectionError) or any(
        token in text for token in ("connection", "network", "dns", "unreachable", "offline")
    ):
        return "NETWORK_ERROR", "Unable to reach the AI service. Check your internet connection."

    if any(token in text for token in ("api key", "api_key", "unauthorized", "permission", "401", "403")):
        return "INVALID_API_KEY", "The configured Gemini API key was rejected."

    return "API_ERROR", "The AI service could not process this request right now."
