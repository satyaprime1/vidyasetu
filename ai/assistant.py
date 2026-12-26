"""Hybrid offline-first AI assistant for VidyaSetu.

- ONLINE MODE: Calls Google Gemini API for dynamic Telugu/English explanations,
  practice questions, and revision notes, and caches useful responses locally.
- OFFLINE MODE: Never calls Gemini API; serves cached explanations, predefined
  Class 8 summaries, or downloaded lesson matches, and clearly informs the
  student when a requested feature requires internet access.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ai.cache import AIResponseCache
from ai.config import AIConfig, get_ai_config
from ai.offline_assistant import find_predefined_explanation, search_downloaded_lessons
from ai.prompts import PROMPT_TYPES, SUPPORTED_LANGUAGES, build_prompt


@dataclass
class AIResponse:
    """Standardized response envelope distinguishing live Gemini vs offline assistance."""

    success: bool
    response_text: str
    language: str
    response_type: str
    model: str
    source: str = "none"  # gemini_live | local_cache | predefined_offline | downloaded_lesson | none
    is_generative: bool = False
    requires_internet: bool = False
    error: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        """Serialize response to a JSON-compatible dictionary."""

        return {
            "success": self.success,
            "response_text": self.response_text,
            "language": self.language,
            "response_type": self.response_type,
            "model": self.model,
            "source": self.source,
            "is_generative": self.is_generative,
            "requires_internet": self.requires_internet,
            "error": self.error,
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
        response_text="",
        language=language,
        response_type=response_type,
        model=model,
        source="none",
        is_generative=False,
        requires_internet=requires_internet,
        error={
            "code": code,
            "message": message,
            "offline_fallback": offline_fallback,
        },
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
    """Hybrid offline-first wrapper around local cache, offline lessons, and Gemini."""

    def __init__(
        self,
        config: AIConfig | None = None,
        client: Any | None = None,
        cache: AIResponseCache | None = None,
    ) -> None:
        self.config = config or get_ai_config()
        self._client = client
        self.cache = cache if cache is not None else AIResponseCache()

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client

        try:
            from google import genai  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError("SDK_NOT_INSTALLED") from exc

        self._client = genai.Client(api_key=self.config.api_key)
        return self._client

    def _try_offline_assistance(
        self,
        question: str,
        language: str,
        response_type: str,
        downloaded_lessons: list[dict[str, Any]] | None,
    ) -> AIResponse | None:
        """Resolve from local cache, predefined summaries, or downloaded lessons (never generative)."""

        cached = self.cache.get(question=question, language=language, response_type=response_type)
        if cached is not None:
            return AIResponse(
                success=True,
                response_text=cached["response_text"],
                language=language,
                response_type=response_type,
                model="offline-cache",
                source="local_cache",
                is_generative=False,
                requires_internet=False,
                error=None,
            )

        # Dynamic generation requests (e.g. fresh practice questions) should not pretend
        # a static summary is a newly generated quiz, unless a cached copy existed above.
        if response_type in {"concept_explanation", "doubt_clarification", "revision_notes"}:
            predefined = find_predefined_explanation(question=question, language=language)
            if predefined is not None:
                return AIResponse(
                    success=True,
                    response_text=predefined,
                    language=language,
                    response_type=response_type,
                    model="offline-local",
                    source="predefined_offline",
                    is_generative=False,
                    requires_internet=False,
                    error=None,
                )

            lesson_match = search_downloaded_lessons(
                question=question,
                downloaded_lessons=downloaded_lessons,
                language=language,
            )
            if lesson_match is not None:
                return AIResponse(
                    success=True,
                    response_text=lesson_match,
                    language=language,
                    response_type=response_type,
                    model="offline-local",
                    source="downloaded_lesson",
                    is_generative=False,
                    requires_internet=False,
                    error=None,
                )

        return None

    def ask(
        self,
        question: str,
        language: str = "te",
        response_type: str = "concept_explanation",
        lesson_context: str | None = None,
        extra_context: str | None = None,
        is_online: bool = True,
        downloaded_lessons: list[dict[str, Any]] | None = None,
    ) -> AIResponse:
        """Serve hybrid online Gemini or offline local assistance safely."""

        clean_lang = (language or "te").strip().lower()
        clean_type = (response_type or "concept_explanation").strip().lower()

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

        # OFFLINE MODE: Never attempt Gemini API calls.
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
                    "This AI feature requires an internet connection. "
                    "Your downloaded lessons, notes, and quizzes remain available offline."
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
                message="The AI service returned an empty or unexpected response.",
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
            response_text=clean_text,
            language=clean_lang,
            response_type=clean_type,
            model=self.config.model_name,
            source="gemini_live",
            is_generative=True,
            requires_internet=False,
            error=None,
        )


def ask_assistant(
    question: str,
    language: str = "te",
    response_type: str = "concept_explanation",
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
