"""Analyzes repeated wrong-answer patterns without assuming every slip is a misconception."""

from __future__ import annotations

from typing import Any


def analyze_error_patterns(incorrect_attempts: list[dict[str, Any]] | None) -> dict[str, dict[str, Any]]:
    """Classify repeated mistakes as confirmed_pattern vs isolated_slip."""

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
        summary[topic] = {
            "topic": topic,
            "error_count": cnt,
            "classification": "confirmed_pattern" if cnt >= 2 else "isolated_slip",
            "wrong_answers": info["wrong_answers"],
        }
    return summary
