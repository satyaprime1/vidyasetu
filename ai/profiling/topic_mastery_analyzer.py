"""Explainable topic-level mastery analyzer grounded in real quiz attempts."""

from __future__ import annotations

from typing import Any


def analyze_topic_mastery(
    quiz_attempts: list[dict[str, Any]] | None,
    *,
    min_attempts_for_conclusion: int = 2,
) -> dict[str, dict[str, Any]]:
    """Compute topic accuracy, miss counts, and conservative mastery status."""

    attempts = quiz_attempts or []
    buckets: dict[str, dict[str, Any]] = {}

    for att in attempts:
        if not isinstance(att, dict):
            continue
        lesson_id = str(att.get("lesson_id") or "").strip() or None
        topic = str(att.get("topic") or lesson_id or "").strip()
        score = att.get("score")
        total = att.get("total_questions")
        wrong_topics = att.get("incorrect_topics") or []

        if topic and isinstance(score, (int, float)) and isinstance(total, (int, float)) and total > 0:
            pct = (float(score) / float(total)) * 100.0
            b = buckets.setdefault(topic, {"scores": [], "misses": 0, "lesson_id": lesson_id})
            b["scores"].append(pct)
            if lesson_id and not b["lesson_id"]:
                b["lesson_id"] = lesson_id

        for wt in wrong_topics:
            wt_name = str(wt).strip()
            if wt_name:
                b = buckets.setdefault(wt_name, {"scores": [], "misses": 0, "lesson_id": lesson_id})
                b["misses"] += 1
                if lesson_id and not b["lesson_id"]:
                    b["lesson_id"] = lesson_id

    result: dict[str, dict[str, Any]] = {}
    for topic, data in buckets.items():
        scores = data["scores"]
        misses = data["misses"]
        evidence_count = max(len(scores), misses)
        avg_pct = round(sum(scores) / len(scores), 1) if scores else None

        if evidence_count < min_attempts_for_conclusion and misses < 2:
            status = "insufficient_data"
            reason = f"Only {evidence_count} recorded data point(s); need at least {min_attempts_for_conclusion} attempts."
        elif misses >= 2 or (avg_pct is not None and avg_pct < 60.0):
            status = "needs_revision"
            reason = f"Repeated mistakes ({misses}) or low average accuracy ({avg_pct}%)."
        elif avg_pct is not None and avg_pct >= 80.0 and misses == 0:
            status = "mastered"
            reason = f"Consistent accuracy ({avg_pct}%) across {len(scores)} attempt(s) with zero topic misses."
        else:
            status = "developing"
            reason = f"Moderate performance ({avg_pct}%) across {len(scores)} attempt(s)."

        result[topic] = {
            "topic": topic,
            "status": status,
            "accuracy_percent": avg_pct,
            "attempts": len(scores),
            "misses": misses,
            "lesson_id": data["lesson_id"],
            "evidence": reason,
        }

    return result
