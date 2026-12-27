"""Analyzes repeated wrong-answer patterns without assuming every slip is a misconception."""

from __future__ import annotations

from typing import Any


def analyze_error_patterns(
    incorrect_attempts: list[dict[str, Any]] | None,
    *,
    overall_accuracy: float | None = None,
) -> dict[str, dict[str, Any]]:
    """Classify repeated mistakes as confirmed_pattern vs careless/isolated slip."""

    attempts = incorrect_attempts or []
    topic_counts: dict[str, dict[str, Any]] = {}

    for item in attempts:
        if not isinstance(item, dict):
            continue
        topic = str(item.get("topic") or "").strip()
        if not topic:
            continue
        bucket = topic_counts.setdefault(topic, {"count": 0, "wrong_answers": []})
        bucket["count"] += 1
        ans = str(item.get("selected_answer") or "").strip()
        if ans:
            bucket["wrong_answers"].append(ans)

    summary: dict[str, dict[str, Any]] = {}
    for topic, info in topic_counts.items():
        cnt = info["count"]
        if cnt >= 2:
            classification = "confirmed_pattern"
        elif overall_accuracy is not None and overall_accuracy >= 80.0:
            classification = "possible_careless_mistake"
        else:
            classification = "isolated_slip"

        summary[topic] = {
            "topic": topic,
            "error_count": cnt,
            "classification": classification,
            "wrong_answers": info["wrong_answers"],
        }
    return summary
