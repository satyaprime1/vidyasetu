"""Hybrid offline-first, context-aware AI assistant orchestrator for VidyaSetu."""

from __future__ import annotations

import time
from typing import Any

from ai.cache_manager import AIResponseCache
from ai.config import AIConfig, get_ai_config
from ai.context_manager import (
    LearningContext,
    check_lesson_relevance,
    is_ambiguous_question,
    trim_conversation_history,
)
from ai.gemini_service import GeminiService
from ai.language_handler import resolve_language
from ai.offline_engine import resolve_offline_hierarchy
from ai.prompt_engine import PROMPT_TYPES, build_prompt, normalize_prompt_type
from ai.quiz_generator import parse_practice_questions
from ai.response_handler import AIResponse, build_error_response, build_success_response
from ai.response_validator import (
    parse_json_strict,
    validate_ai_response_payload,
    validate_concept_explanation,
    validate_revision_notes,
    validate_step_by_step,
)
from ai.safety_checker import check_input_safety

MAX_QUESTION_LENGTH = 2000


class VidyaSetuAssistant:
    """Context-aware, bilingual, offline-first AI assistant for Class 8 learning."""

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

    def ask(
        self,
        question: str,
        language: str = "te",
        response_type: str = "explanation",
        lesson_context: str | None = None,
        extra_context: str | None = None,
        is_online: bool = True,
        downloaded_lessons: list[dict[str, Any]] | None = None,
        *,
        class_level: int = 8,
        subject: str | None = None,
        chapter: str | None = None,
        lesson_id: str | None = None,
        lesson_content: str | None = None,
        assessment_mode: bool = False,
        conversation_history: list[dict[str, str]] | None = None,
        learning_progress: dict[str, Any] | None = None,
    ) -> AIResponse:
        """Serve hybrid online Gemini or 5-level offline local assistance safely."""

        start_ts = time.perf_counter()
        resp = self._ask_impl(
            question=question,
            language=language,
            response_type=response_type,
            lesson_context=lesson_context,
            extra_context=extra_context,
            is_online=is_online,
            downloaded_lessons=downloaded_lessons,
            class_level=class_level,
            subject=subject,
            chapter=chapter,
            lesson_id=lesson_id,
            lesson_content=lesson_content,
            assessment_mode=assessment_mode,
            conversation_history=conversation_history,
            learning_progress=learning_progress,
        )
        resp.latency_ms = round((time.perf_counter() - start_ts) * 1000.0, 3)
        return resp

    def _ask_impl(
        self,
        *,
        question: str,
        language: str,
        response_type: str,
        lesson_context: str | None,
        extra_context: str | None,
        is_online: bool,
        downloaded_lessons: list[dict[str, Any]] | None,
        class_level: int,
        subject: str | None,
        chapter: str | None,
        lesson_id: str | None,
        lesson_content: str | None,
        assessment_mode: bool,
        conversation_history: list[dict[str, str]] | None,
        learning_progress: dict[str, Any] | None,
    ) -> AIResponse:

        clean_type = normalize_prompt_type(response_type)

        try:
            lang_res = resolve_language(question, preferred_language=language)
            out_lang = lang_res.output_language
        except ValueError as exc:
            return build_error_response(
                code="INVALID_INPUT",
                message=str(exc),
                language="te",
                response_type=clean_type,
                model=self.config.model_name,
                offline_fallback=False,
            )

        if clean_type not in PROMPT_TYPES:
            return build_error_response(
                code="INVALID_INPUT",
                message=f"Unsupported response_type '{response_type}'. Use one of: {', '.join(PROMPT_TYPES)}.",
                language=out_lang,
                response_type=clean_type,
                model=self.config.model_name,
                offline_fallback=False,
            )

        try:
            learning_ctx = LearningContext(
                class_level=class_level,
                subject=subject,
                chapter=chapter,
                lesson_id=lesson_id,
                lesson_content=lesson_content or lesson_context,
                preferred_language=out_lang,
                question_type=clean_type,
                conversation_history=tuple(trim_conversation_history(conversation_history)),
                learning_progress=learning_progress,
            )
            learning_ctx.validate()
        except ValueError as exc:
            return build_error_response(
                code="INVALID_INPUT",
                message=str(exc),
                language=out_lang,
                response_type=clean_type,
                model=self.config.model_name,
                offline_fallback=False,
            )

        ctx_mode = learning_ctx.context_mode()

        if not (question or "").strip():
            return build_error_response(
                code="INVALID_INPUT",
                message="Question or topic must be a non-empty string.",
                language=out_lang,
                response_type=clean_type,
                model=self.config.model_name,
                offline_fallback=False,
                context_mode=ctx_mode,
            )

        if len(question.strip()) > MAX_QUESTION_LENGTH:
            return build_error_response(
                code="INVALID_INPUT",
                message=f"Question exceeds maximum allowed length of {MAX_QUESTION_LENGTH} characters.",
                language=out_lang,
                response_type=clean_type,
                model=self.config.model_name,
                offline_fallback=False,
                context_mode=ctx_mode,
            )

        safe_ok, safe_msg = check_input_safety(question)
        if not safe_ok:
            return build_error_response(
                code="INVALID_INPUT",
                message=safe_msg or "Invalid educational question.",
                language=out_lang,
                response_type=clean_type,
                model=self.config.model_name,
                offline_fallback=False,
                context_mode=ctx_mode,
            )

        if is_ambiguous_question(question):
            clarification_msg = (
                "దయచేసి మీ ప్రశ్నను కొంచెం వివరంగా అడగండి (ఉదాహరణకు పాఠం లేదా అంశం పేరు చెప్పండి)."
                if out_lang == "te"
                else "Please clarify your question by including the specific topic or concept you want help with."
            )
            return build_error_response(
                code="CLARIFICATION_NEEDED",
                message=clarification_msg,
                language=out_lang,
                response_type=clean_type,
                model="offline-local",
                offline_fallback=False,
                context_mode=ctx_mode,
            )

        system_instruction, user_prompt = build_prompt(
            prompt_type=clean_type,
            question=question,
            language=out_lang,
            lesson_context=None if learning_ctx.has_lesson_text() else lesson_context,
            extra_context=extra_context,
            learning_context=learning_ctx,
        )

        # OFFLINE MODE: Strictly 5-level offline hierarchy, zero Gemini calls.
        if not is_online:
            offline_hit = resolve_offline_hierarchy(
                question=question,
                language=out_lang,
                response_type=clean_type,
                cache=self.cache,
                learning_context=learning_ctx,
                downloaded_lessons=downloaded_lessons,
            )
            if offline_hit is not None:
                offline_hit.context_mode = ctx_mode
                validate_ai_response_payload(offline_hit.to_dict())
                return offline_hit

            return build_error_response(
                code="OFFLINE_INTERNET_REQUIRED",
                message=(
                    "Internet connection is required for a new AI-generated response. "
                    "Your downloaded lessons, cached explanations, and quizzes remain available offline."
                ),
                language=out_lang,
                response_type=clean_type,
                model="offline-local",
                offline_fallback=True,
                requires_internet=True,
                context_mode=ctx_mode,
            )

        # ONLINE MODE: Check cache first to avoid duplicate/unnecessary Gemini requests.
        ctx_fp = learning_ctx.context_fingerprint()
        cached_hit = self.cache.get(
            question=question,
            language=out_lang,
            response_type=clean_type,
            subject=learning_ctx.subject,
            lesson_id=learning_ctx.lesson_id,
            context_fingerprint=ctx_fp,
        )
        if cached_hit is not None:
            resp = build_success_response(
                source="local_cache",
                language=out_lang,
                response_type=clean_type,
                response=cached_hit["response_text"],
                model="offline-cache",
                context_mode=ctx_mode,
            )
            validate_ai_response_payload(resp.to_dict())
            return resp

        # Check relevance when lesson_content is supplied to warn if outside lesson scope.
        relevant, relevance_reason = check_lesson_relevance(question, learning_ctx.lesson_content)
        if not relevant and relevance_reason == "outside_supplied_lesson":
            user_prompt = (
                f"{user_prompt}\n\nNote: The student's question may be outside the supplied lesson "
                "content. State clearly if the supplied lesson does not cover it."
            )

        gemini_result = self.gemini_service.generate(
            system_instruction=system_instruction,
            user_prompt=user_prompt,
        )
        if gemini_result.ok:
            structured_data: Any | None = None
            stripped = gemini_result.text.lstrip()
            looks_like_json = stripped.startswith("[") or stripped.startswith("{") or stripped.startswith("```json")

            if clean_type == "practice_questions":
                try:
                    structured_data = parse_practice_questions(
                        gemini_result.text,
                        assessment_mode=assessment_mode,
                    )
                except ValueError:
                    # One controlled regeneration attempt on invalid quiz structure
                    regen = self.gemini_service.generate(
                        system_instruction=system_instruction,
                        user_prompt=(
                            f"{user_prompt}\n\nIMPORTANT: Return ONLY a valid JSON array of MCQs "
                            "with exactly 4 unique options and no duplicate questions."
                        ),
                    )
                    if regen.ok:
                        try:
                            structured_data = parse_practice_questions(
                                regen.text,
                                assessment_mode=assessment_mode,
                            )
                            gemini_result = regen
                        except ValueError:
                            structured_data = None
                    if structured_data is None and looks_like_json:
                        fallback_hit = resolve_offline_hierarchy(
                            question=question,
                            language=out_lang,
                            response_type=clean_type,
                            cache=self.cache,
                            learning_context=learning_ctx,
                            downloaded_lessons=downloaded_lessons,
                        )
                        if fallback_hit is not None:
                            fallback_hit.context_mode = ctx_mode
                            validate_ai_response_payload(fallback_hit.to_dict())
                            return fallback_hit
                        return build_error_response(
                            code="UNEXPECTED_RESPONSE",
                            message="The AI service returned invalid quiz JSON.",
                            language=out_lang,
                            response_type=clean_type,
                            model=self.config.model_name,
                            offline_fallback=True,
                            context_mode=ctx_mode,
                        )
            elif looks_like_json and clean_type in {"explanation", "revision_notes", "step_by_step"}:
                try:
                    parsed_obj = parse_json_strict(gemini_result.text)
                    if clean_type == "explanation":
                        structured_data = validate_concept_explanation(parsed_obj)
                    elif clean_type == "revision_notes":
                        structured_data = validate_revision_notes(parsed_obj)
                    elif clean_type == "step_by_step":
                        structured_data = validate_step_by_step(parsed_obj)
                except ValueError:
                    fallback_hit = resolve_offline_hierarchy(
                        question=question,
                        language=out_lang,
                        response_type=clean_type,
                        cache=self.cache,
                        learning_context=learning_ctx,
                        downloaded_lessons=downloaded_lessons,
                    )
                    if fallback_hit is not None:
                        fallback_hit.context_mode = ctx_mode
                        validate_ai_response_payload(fallback_hit.to_dict())
                        return fallback_hit
                    return build_error_response(
                        code="UNEXPECTED_RESPONSE",
                        message=f"The AI service returned malformed {clean_type} JSON.",
                        language=out_lang,
                        response_type=clean_type,
                        model=self.config.model_name,
                        offline_fallback=True,
                        context_mode=ctx_mode,
                    )

            self.cache.set(
                question=question,
                language=out_lang,
                response_type=clean_type,
                response_text=gemini_result.text,
                model=self.config.model_name,
                subject=learning_ctx.subject,
                lesson_id=learning_ctx.lesson_id,
                context_fingerprint=ctx_fp,
            )
            resp = build_success_response(
                source="gemini",
                language=out_lang,
                response_type=clean_type,
                response=gemini_result.text,
                model=self.config.model_name,
                context_mode=ctx_mode,
                structured_data=structured_data,
            )
            validate_ai_response_payload(resp.to_dict())
            return resp

        # Graceful offline fallback when Gemini fails online.
        offline_hit = resolve_offline_hierarchy(
            question=question,
            language=out_lang,
            response_type=clean_type,
            cache=self.cache,
            learning_context=learning_ctx,
            downloaded_lessons=downloaded_lessons,
        )
        if offline_hit is not None:
            offline_hit.context_mode = ctx_mode
            validate_ai_response_payload(offline_hit.to_dict())
            return offline_hit

        error_code = gemini_result.error_code or "API_ERROR"
        return build_error_response(
            code=error_code,
            message=gemini_result.error_message or "The AI service could not process this request right now.",
            language=out_lang,
            response_type=clean_type,
            model=self.config.model_name,
            offline_fallback=True,
            requires_internet=(error_code == "NETWORK_ERROR"),
            context_mode=ctx_mode,
        )


def ask_assistant(
    question: str,
    language: str = "te",
    response_type: str = "explanation",
    lesson_context: str | None = None,
    extra_context: str | None = None,
    is_online: bool = True,
    downloaded_lessons: list[dict[str, Any]] | None = None,
    **kwargs: Any,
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
        **kwargs,
    ).to_dict()
