"""5-level offline-first learning assistance engine (never calls Gemini)."""

from __future__ import annotations

from typing import Any

from ai.cache_manager import AIResponseCache
from ai.context_manager import LearningContext
from ai.offline_assistant import (
    find_predefined_explanation,
    rule_based_offline_help,
)
from ai.relevance_ranker import rank_lesson_matches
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
    """Execute the 5-level Round 3 offline fallback hierarchy without ever calling Gemini.

    1. Exact cached answer (`local_cache`)
    2. Relevant cached explanation (`local_cache`)
    3. Downloaded lesson content (`local_content`)
    4. Predefined educational explanation (`predefined`) & rule-based guides (`local_content`)
    5. Return None so caller emits clear OFFLINE_INTERNET_REQUIRED message.
    """

    ctx_fp = learning_context.context_fingerprint()

    # 1. Exact cached answer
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

    # 2. Relevant cached explanation in compatible language/lesson/subject
    relevant_cached = cache.find_relevant_cached(
        question=question,
        language=language,
        response_type=response_type,
        subject=learning_context.subject,
        lesson_id=learning_context.lesson_id,
    )
    if relevant_cached is not None:
        return build_success_response(
            source="local_cache",
            language=language,
            response_type=response_type,
            response=relevant_cached["response_text"],
            model="offline-cache",
        )

    if response_type not in {
        "explanation",
        "doubt_clarification",
        "revision_notes",
        "step_by_step",
        "real_life_example",
        "chapter_summary",
    }:
        return None

    # 3. Downloaded lesson content (and supplied lesson_content if present)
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

    ranked = rank_lesson_matches(
        question=question,
        lessons=lessons_pool,
        language=language,
        subject=learning_context.subject,
        lesson_id=learning_context.lesson_id,
    )
    if ranked:
        return build_success_response(
            source="local_content",
            language=language,
            response_type=response_type,
            response=ranked[0]["snippet"],
            model="offline-local",
        )

    # 4a. Predefined Telugu and English explanations
    predefined = find_predefined_explanation(question=question, language=language)
    if predefined is not None:
        return build_success_response(
            source="predefined",
            language=language,
            response_type=response_type,
            response=predefined,
            model="offline-predefined",
        )

    # 4b. Keyword/rule-based learning assistance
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

    # 5. Clear unavailable-answer signal
    return None
