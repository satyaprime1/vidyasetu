"""Deterministic, offline-safe spaced-revision scheduler."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from ai.retention_engine.longitudinal_analyzer import parse_timestamp

PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def _compute_interval_and_priority(
    profile: dict[str, Any],
    prediction: dict[str, Any],
) -> tuple[int, str, str, str, str]:
    """Return (interval_days, priority, reason, objective, activity)."""
    topic = profile["topic"]
    state = profile.get("state", "insufficient_evidence")
    risk_band = prediction.get("risk_band", "uncertain")
    stability = float(prediction.get("memory_stability_days") or 3.0)
    days_since = profile.get("days_since_last_activity")

    if state == "insufficient_evidence" or prediction.get("cold_start"):
        return (
            1,
            "low",
            f"Limited practice data for {topic}; schedule a short baseline check.",
            f"Establish baseline understanding of {topic}.",
            "short_diagnostic_quiz",
        )

    if state == "retention_decline" or risk_band == "high":
        return (
            0 if (days_since is not None and days_since >= 7) else 1,
            "high",
            f"{topic} shows retention decline or high forgetting risk.",
            f"Restore core recall and fix gaps in {topic}.",
            "active_recall_and_review",
        )

    if state == "requires_reassessment" or risk_band == "medium":
        return (
            1,
            "medium",
            f"{topic} requires reassessment to verify sustained understanding.",
            f"Verify retention of {topic} without hints.",
            "timed_active_recall",
        )

    if state == "newly_learned":
        return (
            3,
            "medium",
            f"{topic} was recently learned; reinforce before memory decays.",
            f"Consolidate {topic} into long-term memory.",
            "spaced_practice_questions",
        )

    # currently_understood
    interval = max(7, min(30, int(round(stability * 1.4))))
    return (
        interval,
        "low",
        f"{topic} is currently understood; schedule maintenance check in {interval} days.",
        f"Maintain long-term mastery of {topic}.",
        "quick_recall_check",
    )


def generate_revision_schedule(
    longitudinal_profile: dict[str, Any],
    retention_predictions: dict[str, Any],
    *,
    existing_pending_topics: list[str] | None = None,
    reference_time: datetime | str | None = None,
    max_items: int = 5,
) -> dict[str, Any]:
    """Generate a deduplicated, explainable spaced-revision schedule."""
    ref_dt = (
        parse_timestamp(reference_time)
        or parse_timestamp(longitudinal_profile.get("reference_time"))
        or datetime.now(timezone.utc)
    )
    pred_by_topic = {
        p["topic"]: p for p in retention_predictions.get("predictions", [])
    }
    already_pending = {t.strip().lower() for t in (existing_pending_topics or []) if t}

    scheduled: list[dict[str, Any]] = []
    seen_topics: set[str] = set()

    for profile in longitudinal_profile.get("concept_profiles", []):
        topic = profile["topic"]
        norm = topic.strip().lower()
        if norm in seen_topics or norm in already_pending:
            continue
        seen_topics.add(norm)

        pred = pred_by_topic.get(topic, {})
        interval_days, priority, reason, objective, activity = _compute_interval_and_priority(
            profile, pred
        )
        due_dt = ref_dt + timedelta(days=interval_days)
        is_due_now = interval_days <= 1

        evidence = list(profile.get("evidence", [])) + list(pred.get("evidence", []))

        scheduled.append({
            "topic": topic,
            "state": profile.get("state"),
            "forgetting_risk": pred.get("forgetting_risk"),
            "risk_band": pred.get("risk_band"),
            "interval_days": interval_days,
            "due_date": due_dt.date().isoformat(),
            "due_timestamp": due_dt.isoformat(),
            "is_due_now": is_due_now,
            "priority": priority,
            "reason": reason,
            "learning_objective": objective,
            "recommended_activity": activity,
            "supporting_evidence": evidence,
            "source": "local_scheduler",
        })

    scheduled.sort(
        key=lambda item: (
            PRIORITY_ORDER.get(item["priority"], 9),
            item["interval_days"],
            -(item["forgetting_risk"] if item["forgetting_risk"] is not None else -1.0),
            item["topic"],
        )
    )

    capped = scheduled[: max(1, int(max_items))]
    return {
        "reference_time": ref_dt.isoformat(),
        "schedule": capped,
        "total_candidates": len(scheduled),
        "due_now_count": sum(1 for item in capped if item["is_due_now"]),
        "source": "local_scheduler",
    }
