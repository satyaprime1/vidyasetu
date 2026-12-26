"""Hybrid offline-first AI assistant for VidyaSetu (Round 2).

- ONLINE MODE: Checks connectivity, calls Google Gemini API for dynamic
  Telugu/English explanations, practice questions, revision notes, and
  step-by-step solutions, and caches suitable responses locally.
- OFFLINE MODE: Never attempts Gemini API requests; searches locally cached
  explanations, downloaded lesson content, and predefined Class 8 summaries,
  and clearly reports when internet access is required for a new AI answer.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ai.cache import AIResponseCache
from ai.config import AIConfig, get_ai_config
from ai.offline_assistant import find_predefined_explanation, search_downloaded_lessons
from ai.prompts import (
    PROMPT_TYPES,
    SUPPORTED_LANGUAGES,
    build_prompt,
    normalize_prompt_type,
)


@dataclass
class AIResponse:
    """Standardized JSON response contract for backend and frontend integration."""

    success: bool
    source: str  # "gemini" | "local_cache" | "local_content" | "none"
    language: str
    response_type: str
    response: str
    error: dict[str, Any] | None = None
    is_generative: bool = False
    requires_internet: bool = False
    model: str = "offline-local"

    def to_dict(self) -> dict[str, Any]:
        """Serialize response to a JSON-compatible dictionary."""

        return {
            "success": self.success,
            "source": self.source,
            "language": self.language,
            "response_type": self.response_type,
            "response": self.response,
            "error": self.error,
            "is_generative": self.is_generative,
            "requires_internet": self.requires_internet,
            "model": self.model,
        }


def _error_response(
    code: str,
    message: str,
    language: str,
    response_type: str,
    model: str,
    offline_fallback: bool = True,
    requires_internet: bool = False,
) -> AIResponse:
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
    )


def _classify_exception(exc: Exception) -> tuple[str, str]:
    """Map SDK or network exceptions to stable, non-sensitive error codes."""

    name = type(exc).__name__.lower()
    text = str(exc).lower()

    if isinstance(exc, TimeoutError) or "timeout" in name or "timed out" in text:
        return "API_TIMEOUT", "The AI service took too long to respond. Please try again."

    if isinstance(exc, ConnectionError) or any(
        token in text for token in ("connection", "network", "dns", "unreachable", "offline")
    ):
        return "NETWORK_ERROR", "Unable to reach the AI service. Check your internet connection."

    if any(token in text for token in ("api key", "api_key", "unauthorized", "permission", "401", "403")):
        return "INVALID_API_KEY", "The configured Gemini API key was rejected."

    return "API_ERROR", "The AI service could not process this request right now."


class VidyaSetuAssistant:
    """Hybrid offline-first AI assistant supporting Gemini + local cache + offline content."""

    def __init__(
        self,
        config: AIConfig | None = None,
        client: Any | None = None,
        cache: AIResponseCache | None = None,
    ) -> None:
        self.config = config or get_ai_config()
        self._client = client
        self.cache = cache if cache is not None else AIResponseCache(self.config.cache_path)

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client

        try:
            from google import genai  # type: ignore[import-not-found]
            from google.genai import types  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError("SDK_NOT_INSTALLED") from exc

        timeout_ms = max(1000, int(self.config.timeout_seconds * 1000))
        self._client = genai.Client(
            api_key=self.config.api_key,
            http_options=types.HttpOptions(timeout=timeout_ms),
        )
        return self._client

    def _try_offline_assistance(
        self,
        question: str,
        language: str,
        response_type: str,
        downloaded_lessons: list[dict[str, Any]] | None,
    ) -> AIResponse | None:
        """Resolve from local cache, downloaded lessons, or predefined summaries (never generative)."""

        cached = self.cache.get(question=question, language=language, response_type=response_type)
        if cached is not None:
            return AIResponse(
                success=True,
                source="local_cache",
                language=language,
                response_type=response_type,
                response=cached["response_text"],
                error=None,
                is_generative=False,
                requires_internet=False,
                model="offline-cache",
            )

        # Static local content can answer concept/doubt/revision/step queries offline,
        # without pretending to generate brand-new practice quizzes.
        if response_type in {"explanation", "doubt_clarification", "revision_notes", "step_by_step"}:
            lesson_match = search_downloaded_lessons(
                question=question,
                downloaded_lessons=downloaded_lessons,
                language=language,
            )
            if lesson_match is not None:
                return AIResponse(
                    success=True,
                    source="local_content",
                    language=language,
                    response_type=response_type,
                    response=lesson_match,
                    error=None,
                    is_generative=False,
                    requires_internet=False,
                    model="offline-local",
                )

            predefined = find_predefined_explanation(question=question, language=language)
            if predefined is not None:
                return AIResponse(
                    success=True,
                    source="local_content",
                    language=language,
                    response_type=response_type,
                    response=predefined,
                    error=None,
                    is_generative=False,
                    requires_internet=False,
                    model="offline-local",
                )

        return None

    def ask(
        self,
        question: str,
        language: str = "te",
        response_type: str = "explanation",
        lesson_context: str | None = None,
        extra_context: str | None = None,
        is_online: bool = True,
        downloaded_lessons: list[dict[str, Any]] | None = None,
    ) -> AIResponse:
        """Serve hybrid online Gemini or offline local assistance safely."""

        clean_lang = (language or "te").strip().lower()
        clean_type = normalize_prompt_type(response_type)

        if clean_lang not in SUPPORTED_LANGUAGES:
            return _error_response(
                code="INVALID_INPUT",
                message=f"Unsupported language '{language}'. Use one of: {', '.join(sorted(SUPPORTED_LANGUAGES))}.",
                language=clean_lang or "te",
                response_type=clean_type,
                model=self.config.model_name,
                offline_fallback=False,
            )

        if clean_type not in PROMPT_TYPES:
            return _error_response(
                code="INVALID_INPUT",
                message=f"Unsupported response_type '{response_type}'. Use one of: {', '.join(PROMPT_TYPES)}.",
                language=clean_lang,
                response_type=clean_type,
                model=self.config.model_name,
                offline_fallback=False,
            )

        try:
            system_instruction, user_prompt = build_prompt(
                prompt_type=clean_type,
                question=question,
                language=clean_lang,
                lesson_context=lesson_context,
                extra_context=extra_context,
            )
        except ValueError as exc:
            return _error_response(
                code="INVALID_INPUT",
                message=str(exc),
                language=clean_lang,
                response_type=clean_type,
                model=self.config.model_name,
                offline_fallback=False,
            )

        # OFFLINE MODE: Never attempt Gemini API requests.
        if not is_online:
            offline_hit = self._try_offline_assistance(
                question=question,
                language=clean_lang,
                response_type=clean_type,
                downloaded_lessons=downloaded_lessons,
            )
            if offline_hit is not None:
                return offline_hit

            return _error_response(
                code="OFFLINE_INTERNET_REQUIRED",
                message=(
                    "Internet connection is required for a new AI-generated response. "
                    "Your downloaded lessons, cached explanations, and quizzes remain available offline."
                ),
                language=clean_lang,
                response_type=clean_type,
                model="offline-local",
                offline_fallback=True,
                requires_internet=True,
            )

        # ONLINE MODE: Attempt Gemini API, with graceful fallback if unavailable.
        if self._client is None and not self.config.is_configured():
            offline_hit = self._try_offline_assistance(
                question=question,
                language=clean_lang,
                response_type=clean_type,
                downloaded_lessons=downloaded_lessons,
            )
            if offline_hit is not None:
                return offline_hit

            return _error_response(
                code="API_KEY_MISSING",
                message="AI assistant is unavailable because GEMINI_API_KEY is not configured.",
                language=clean_lang,
                response_type=clean_type,
                model=self.config.model_name,
                offline_fallback=True,
            )

        try:
            client = self._get_client()
        except RuntimeError as exc:
            if str(exc) == "SDK_NOT_INSTALLED":
                offline_hit = self._try_offline_assistance(
                    question=question,
                    language=clean_lang,
                    response_type=clean_type,
                    downloaded_lessons=downloaded_lessons,
                )
                if offline_hit is not None:
                    return offline_hit

                return _error_response(
                    code="SDK_NOT_INSTALLED",
                    message="The 'google-genai' package is not installed in this environment.",
                    language=clean_lang,
                    response_type=clean_type,
                    model=self.config.model_name,
                    offline_fallback=True,
                )
            raise

        try:
            raw_response = client.models.generate_content(
                model=self.config.model_name,
                contents=user_prompt,
                config={
                    "system_instruction": system_instruction,
                    "temperature": self.config.temperature,
                    "max_output_tokens": self.config.max_output_tokens,
                },
            )
        except Exception as exc:
            code, message = _classify_exception(exc)
            offline_hit = self._try_offline_assistance(
                question=question,
                language=clean_lang,
                response_type=clean_type,
                downloaded_lessons=downloaded_lessons,
            )
            if offline_hit is not None:
                return offline_hit

            return _error_response(
                code=code,
                message=message,
                language=clean_lang,
                response_type=clean_type,
                model=self.config.model_name,
                offline_fallback=True,
                requires_internet=(code == "NETWORK_ERROR"),
            )

        response_text = getattr(raw_response, "text", None)
        if not isinstance(response_text, str) or not response_text.strip():
            return _error_response(
                code="UNEXPECTED_RESPONSE",
                message="The AI service returned an empty or invalid response.",
                language=clean_lang,
                response_type=clean_type,
                model=self.config.model_name,
                offline_fallback=True,
            )

        clean_text = response_text.strip()
        self.cache.set(
            question=question,
            language=clean_lang,
            response_type=clean_type,
            response_text=clean_text,
            model=self.config.model_name,
        )

        return AIResponse(
            success=True,
            source="gemini",
            language=clean_lang,
            response_type=clean_type,
            response=clean_text,
            error=None,
            is_generative=True,
            requires_internet=False,
            model=self.config.model_name,
        )


def ask_assistant(
    question: str,
    language: str = "te",
    response_type: str = "explanation",
    lesson_context: str | None = None,
    extra_context: str | None = None,
    is_online: bool = True,
    downloaded_lessons: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Convenience function returning a serialized AIResponse dictionary."""

    assistant = VidyaSetuAssistant()
    return assistant.ask(
        question=question,
        language=language,
        response_type=response_type,
        lesson_context=lesson_context,
        extra_context=extra_context,
        is_online=is_online,
        downloaded_lessons=downloaded_lessons,
    ).to_dict()
