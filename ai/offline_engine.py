"""5-level offline-first learning assistance engine (never calls Gemini)."""

from __future__ import annotations

from typing import Any

from ai.cache_manager import AIResponseCache
from ai.context_manager import LearningContext
from ai.offline_assistant import (
    find_predefined_explanation,
    rule_based_offline_help,
    search_downloaded_lessons,
)
from ai.response_handler import AIResponse, build_success_response


def resolve_offline_hierarchy(
    *,
    question: str,
    language: str,
    response_type: str,
    cache: AIResponseCache,
    learning_context: LearningContext,
    downloaded_lessons: list[dict[str, Any]] | None = None,
) -> AIResponse | None:
    """Execute the 5-level offline fallback hierarchy without ever calling Gemini.

    LEVEL 1: Cached answers matching question + language + type + lesson/subject context.
    LEVEL 2: Downloaded lesson content search.
    LEVEL 3: Predefined Telugu & English educational explanations.
    LEVEL 4: Keyword/rule-based study & step-by-step assistance.
    LEVEL 5: Return None so caller emits clear OFFLINE_INTERNET_REQUIRED message.
    """

    ctx_fp = learning_context.context_fingerprint()

    # LEVEL 1: Cached answers for previously asked questions in compatible context.
    cached = cache.get(
        question=question,
        language=language,
        response_type=response_type,
        subject=learning_context.subject,
        lesson_id=learning_context.lesson_id,
        context_fingerprint=ctx_fp,
    )
    if cached is not None:
        return build_success_response(
            source="local_cache",
            language=language,
            response_type=response_type,
            response=cached["response_text"],
            model="offline-cache",
        )

    if response_type not in {
        "explanation",
        "doubt_clarification",
        "revision_notes",
        "step_by_step",
        "chapter_summary",
    }:
        return None

    # LEVEL 2: Search downloaded lesson content (and supplied lesson_content if present).
    lessons_pool = list(downloaded_lessons or [])
    if learning_context.has_lesson_text():
        lessons_pool.insert(
            0,
            {
                "id": learning_context.lesson_id or "active-lesson",
                "title": learning_context.chapter or learning_context.subject or "Current Lesson",
                "summary": learning_context.lesson_content,
                "content": {"sections": []},
            },
        )

    lesson_match = search_downloaded_lessons(
        question=question,
        downloaded_lessons=lessons_pool,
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

    # LEVEL 3: Predefined Telugu and English explanations.
    predefined = find_predefined_explanation(question=question, language=language)
    if predefined is not None:
        return build_success_response(
            source="predefined",
            language=language,
            response_type=response_type,
            response=predefined,
            model="offline-predefined",
        )

    # LEVEL 4: Keyword/rule-based learning assistance.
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
            model="offline-rules",
        )

    # LEVEL 5: No reliable local match exists.
    return None
