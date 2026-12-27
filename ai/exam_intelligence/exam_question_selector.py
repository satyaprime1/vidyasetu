"""Adaptive exam question selector composing existing quiz banks without duplicates."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from ai.exam_intelligence.exam_blueprint import COGNITIVE_CATEGORIES
from ai.quiz_generator import _OFFLINE_QUIZ_BANK
from ai.retention_engine.active_recall_engine import _LOCAL_RETENTION_RECALL_BANK


def _infer_cognitive_category(question_text: str, difficulty: str) -> str:
    lower = question_text.lower()
    if any(tok in lower for tok in ("solve", "calculate", "if a force", "what is the pressure")):
        return "Problem-solving"
    if any(tok in lower for tok in ("why", "happens when", "role does")):
        return "Applying" if difficulty != "easy" else "Understanding"
    if difficulty == "hard" or difficulty == "challenging":
        return "Analysing"
    if difficulty == "easy":
        return "Remembering"
    return "Understanding"


@lru_cache(maxsize=1)
def _build_cached_local_question_pool() -> tuple[dict[str, Any], ...]:
    """Build and cache combined offline Class 8 question banks."""
    combined: list[dict[str, Any]] = []
    seen: set[str] = set()
    for idx, q in enumerate(list(_LOCAL_RETENTION_RECALL_BANK) + list(_OFFLINE_QUIZ_BANK)):
        text_key = str(q.get("question", "")).strip().lower()
        if not text_key or text_key in seen:
            continue
        seen.add(text_key)
        diff = str(q.get("difficulty") or "medium").lower()
        if diff == "challenging":
            diff = "hard"
        combined.append({
            "id": q.get("id") or f"exam_q_{idx + 1}",
            "topic": q.get("topic", "General"),
            "question": q["question"],
            "options": tuple(q.get("options", [])),
            "correct_answer": q.get("correct_answer", ""),
            "explanation": q.get("explanation", ""),
            "difficulty": diff,
            "cognitive_category": q.get("cognitive_category") or _infer_cognitive_category(q["question"], diff),
        })
    return tuple(combined)


def build_combined_local_question_pool() -> list[dict[str, Any]]:
    """Return mutable copies of the cached offline Class 8 question pool."""
    return [{**q, "options": list(q["options"])} for q in _build_cached_local_question_pool()]


def select_exam_questions(
    blueprint: dict[str, Any],
    *,
    weak_topics: list[str] | None = None,
    mode: str = "personalized",
    question_pool: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Select unique, validated questions aligned to blueprint and optional weak topics."""
    pool = list(question_pool) if question_pool is not None else build_combined_local_question_pool()
    target_count = int(blueprint.get("total_questions") or 6)
    marks_each = int(blueprint.get("marks_per_question") or 1)
    weak_set = {t.strip().lower() for t in (weak_topics or []) if t}

    syllabus_topics: set[str] = set()
    for alloc in blueprint.get("chapter_allocations", []):
        for t in alloc.get("topics", []):
            syllabus_topics.add(t.strip().lower())

    def _priority_key(q: dict[str, Any]) -> tuple[int, int, str]:
        topic_lower = str(q.get("topic") or "").strip().lower()
        in_syllabus = 0 if (not syllabus_topics or topic_lower in syllabus_topics) else 1
        is_weak = 0 if (mode == "personalized" and topic_lower in weak_set) else 1
        return (in_syllabus, is_weak, str(q.get("id") or ""))

    ranked = sorted(pool, key=_priority_key)
    selected: list[dict[str, Any]] = []
    seen_texts: set[str] = set()

    for q in ranked:
        if len(selected) >= target_count:
            break
        q_text = str(q.get("question") or "").strip()
        norm = q_text.lower()
        options = q.get("options") or []
        ans = str(q.get("correct_answer") or "").strip()
        if not q_text or norm in seen_texts or len(options) != 4 or ans not in options:
            continue
        seen_texts.add(norm)
        cat = q.get("cognitive_category")
        if cat not in COGNITIVE_CATEGORIES:
            cat = _infer_cognitive_category(q_text, str(q.get("difficulty") or "medium"))
        selected.append({
            "question_id": str(q.get("id") or f"exam_q_{len(selected) + 1}"),
            "topic": q.get("topic", "General"),
            "question": q_text,
            "options": list(options),
            "correct_answer": ans,
            "explanation": q.get("explanation", ""),
            "difficulty": str(q.get("difficulty") or "medium"),
            "cognitive_category": cat,
            "marks": marks_each,
        })

    return selected
