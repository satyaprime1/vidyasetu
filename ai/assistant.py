"""Hybrid offline-first AI assistant for VidyaSetu (Round 2).

Coordinates:
- Input validation and prompt building (`ai/prompts.py`)
- Online Gemini generation (`ai/gemini_service.py`)
- Local caching (`ai/cache.py`)
- Offline lesson search, predefined summaries, and rule-based guides (`ai/offline_assistant.py`)
- Standardized JSON responses (`ai/response_handler.py`)
"""

from __future__ import annotations

from typing import Any

from ai.cache import AIResponseCache
from ai.config import AIConfig, get_ai_config
from ai.gemini_service import GeminiService
from ai.offline_assistant import (
    find_predefined_explanation,
    rule_based_offline_help,
    search_downloaded_lessons,
)
from ai.prompts import (
    PROMPT_TYPES,
    SUPPORTED_LANGUAGES,
    build_prompt,
    normalize_prompt_type,
)
from ai.response_handler import (
    AIResponse,
    build_error_response,
    build_success_response,
)


class VidyaSetuAssistant:
    """Hybrid offline-first orchestrator for VidyaSetu AI learning assistance."""

    def __init__(
        self,
        config: AIConfig | None = None,
        client: Any | None = None,
        cache: AIResponseCache | None = None,
        gemini_service: GeminiService | None = None,
    ) -> None:
        self.config = config or get_ai_config()
        self.cache = cache if cache is not None else AIResponseCache(self.config.cache_path)
        self.gemini_service = (
            gemini_service
            if gemini_service is not None
            else GeminiService(config=self.config, client=client)
        )

    def _try_offline_assistance(
        self,
        question: str,
        language: str,
        response_type: str,
        downloaded_lessons: list[dict[str, Any]] | None,
    ) -> AIResponse | None:
        """Resolve from cache, downloaded lessons, predefined summaries, or rule-based guides."""

        cached = self.cache.get(question=question, language=language, response_type=response_type)
        if cached is not None:
            return build_success_response(
                source="local_cache",
                language=language,
                response_type=response_type,
                response=cached["response_text"],
                model="offline-cache",
            )

        if response_type in {"explanation", "doubt_clarification", "revision_notes", "step_by_step"}:
            lesson_match = search_downloaded_lessons(
                question=question,
                downloaded_lessons=downloaded_lessons,
                language=language,
            )
            if lesson_match is not None:
                return build_success_response(
                    source="local_content",
                    language=language,
                    response_type=response_type,
                    response=lesson_match,
                    model="offline-local",
                )

            predefined = find_predefined_explanation(question=question, language=language)
            if predefined is not None:
                return build_success_response(
                    source="local_content",
                    language=language,
                    response_type=response_type,
                    response=predefined,
                    model="offline-local",
                )

            rule_guide = rule_based_offline_help(
                question=question,
                language=language,
                response_type=response_type,
            )
            if rule_guide is not None:
                return build_success_response(
                    source="local_content",
                    language=language,
                    response_type=response_type,
                    response=rule_guide,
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
            return build_error_response(
                code="INVALID_INPUT",
                message=f"Unsupported language '{language}'. Use one of: {', '.join(sorted(SUPPORTED_LANGUAGES))}.",
                language=clean_lang or "te",
                response_type=clean_type,
                model=self.config.model_name,
                offline_fallback=False,
            )

        if clean_type not in PROMPT_TYPES:
            return build_error_response(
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
            return build_error_response(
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

            return build_error_response(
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
        gemini_result = self.gemini_service.generate(
            system_instruction=system_instruction,
            user_prompt=user_prompt,
        )
        if gemini_result.ok:
            self.cache.set(
                question=question,
                language=clean_lang,
                response_type=clean_type,
                response_text=gemini_result.text,
                model=self.config.model_name,
            )
            return build_success_response(
                source="gemini",
                language=clean_lang,
                response_type=clean_type,
                response=gemini_result.text,
                model=self.config.model_name,
            )

        offline_hit = self._try_offline_assistance(
            question=question,
            language=clean_lang,
            response_type=clean_type,
            downloaded_lessons=downloaded_lessons,
        )
        if offline_hit is not None:
            return offline_hit

        error_code = gemini_result.error_code or "API_ERROR"
        return build_error_response(
            code=error_code,
            message=gemini_result.error_message or "The AI service could not process this request right now.",
            language=clean_lang,
            response_type=clean_type,
            model=self.config.model_name,
            offline_fallback=True,
            requires_internet=(error_code == "NETWORK_ERROR"),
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
