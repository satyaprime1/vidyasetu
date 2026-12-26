"""Personalised question selector using learner profile, difficulty, and mistakes."""

from __future__ import annotations

from typing import Any


def select_questions_for_learner(
    question_pool: list[dict[str, Any]],
    *,
    topic: str | None = None,
    difficulty: str | None = None,
    weak_topics: list[str] | None = None,
    limit: int = 5,
) -> list[dict[str, Any]]:
    """Rank and select questions matching weak topics, target topic, and difficulty."""

    if not question_pool:
        return []

    weak_set = {t.strip().lower() for t in (weak_topics or []) if t and t.strip()}
    target_topic = (topic or "").strip().lower()
    target_diff = (difficulty or "").strip().lower()

    scored: list[tuple[int, dict[str, Any]]] = []
    for q in question_pool:
        if not isinstance(q, dict):
            continue
        q_topic = str(q.get("topic") or "").strip().lower()
        q_diff = str(q.get("difficulty") or "").strip().lower()
        score = 0
        if q_topic in weak_set:
            score += 3
        if target_topic and q_topic == target_topic:
            score += 2
        if target_diff and q_diff == target_diff:
            score += 2
        scored.append((score, q))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _, item in scored[: max(1, limit)]]
