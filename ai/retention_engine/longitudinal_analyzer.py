"""Longitudinal learner intelligence across multiple sessions and timestamps."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from ai.profiling.learner_profile import build_learner_profile

LONGITUDINAL_STATES = (
    "newly_learned",
    "currently_understood",
    "retention_decline",
    "requires_reassessment",
    "insufficient_evidence",
)


def parse_timestamp(value: Any, default: datetime | None = None) -> datetime | None:
    """Parse an ISO-8601 string or datetime into a timezone-aware UTC datetime."""
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if isinstance(value, str) and value.strip():
        text = value.strip()
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        try:
            parsed = datetime.fromisoformat(text)
            return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
        except ValueError:
            return default
    return default


def normalize_topic_key(topic: Any) -> str:
    """Return canonical lowercase key for topic lookups."""
    return str(topic or "General").strip().lower()


def _extract_topic(record: dict[str, Any]) -> str:
    return str(
        record.get("topic")
        or record.get("concept")
        or record.get("lesson_title")
        or record.get("lesson_id")
        or "General"
    ).strip()


def _record_accuracy(record: dict[str, Any]) -> float | None:
    try:
        if "accuracy" in record and record["accuracy"] is not None:
            val = float(record["accuracy"])
            return val / 100.0 if val > 1.0 else max(0.0, min(1.0, val))
        if "score" in record and "total" in record and record["total"]:
            tot = float(record["total"])
            if tot <= 0:
                return None
            return max(0.0, min(1.0, float(record["score"]) / tot))
        if "is_correct" in record and record["is_correct"] is not None:
            return 1.0 if bool(record["is_correct"]) else 0.0
    except (TypeError, ValueError):
        return None
    return None


def _classify_longitudinal_state(
    *,
    attempt_count: int,
    overall_accuracy: float,
    earlier_accuracy: float | None,
    recent_accuracy: float,
    days_since_last: float | None,
    repeated_mistakes: int,
    revision_count: int,
) -> tuple[str, list[str]]:
    """Classify a concept's longitudinal retention state with explicit evidence."""
    evidence: list[str] = []

    if attempt_count < 2:
        evidence.append(f"Only {attempt_count} recorded attempt(s); minimum 2 required for longitudinal trend.")
        return "insufficient_evidence", evidence

    drop = (earlier_accuracy - recent_accuracy) if earlier_accuracy is not None else 0.0

    if earlier_accuracy is not None and earlier_accuracy >= 0.70 and drop >= 0.15:
        evidence.append(
            f"Accuracy dropped from {round(earlier_accuracy * 100, 1)}% to {round(recent_accuracy * 100, 1)}%."
        )
        return "retention_decline", evidence

    if days_since_last is not None and days_since_last >= 14.0:
        evidence.append(
            f"{round(days_since_last, 1)} days elapsed since last attempt; delayed reassessment needed."
        )
        if recent_accuracy < 0.75:
            return "retention_decline", evidence
        return "requires_reassessment", evidence

    if repeated_mistakes >= 2 and recent_accuracy < 0.65:
        evidence.append(
            f"{repeated_mistakes} repeated mistake(s) with recent accuracy {round(recent_accuracy * 100, 1)}%."
        )
        return "requires_reassessment", evidence

    if days_since_last is not None and days_since_last >= 10.0 and recent_accuracy < 0.85:
        evidence.append(
            f"{round(days_since_last, 1)} days since last practice with {round(recent_accuracy * 100, 1)}% accuracy."
        )
        return "retention_decline", evidence

    if attempt_count <= 3 and revision_count == 0 and recent_accuracy >= 0.70:
        evidence.append(
            f"Recently learned across {attempt_count} attempts ({round(recent_accuracy * 100, 1)}% recent accuracy)."
        )
        return "newly_learned", evidence

    if recent_accuracy >= 0.75 and (attempt_count >= 3 or revision_count >= 1):
        evidence.append(
            f"Consistent understanding across {attempt_count} attempts and {revision_count} revision(s) ({round(recent_accuracy * 100, 1)}% recent accuracy)."
        )
        return "currently_understood", evidence

    evidence.append(
        f"Accuracy is {round(overall_accuracy * 100, 1)}% across {attempt_count} attempts; reassessment recommended."
    )
    return "requires_reassessment", evidence


def analyze_longitudinal_history(
    *,
    quiz_attempts: list[dict[str, Any]] | None = None,
    revision_history: list[dict[str, Any]] | None = None,
    progress_records: list[dict[str, Any]] | None = None,
    intervention_history: list[dict[str, Any]] | None = None,
    reference_time: datetime | str | None = None,
) -> dict[str, Any]:
    """Analyze concept-wise learning history over time without duplicating storage."""
    ref_dt = parse_timestamp(reference_time) or datetime.now(timezone.utc)
    attempts = quiz_attempts or []
    revisions = revision_history or []
    progress = progress_records or []
    interventions = intervention_history or []

    base_profile = build_learner_profile(
        progress_records=progress,
        quiz_attempts=attempts,
    )

    events_by_topic: dict[str, list[dict[str, Any]]] = defaultdict(list)
    revisions_by_topic: dict[str, list[dict[str, Any]]] = defaultdict(list)
    interventions_by_topic: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for item in attempts:
        topic = _extract_topic(item)
        ts = parse_timestamp(item.get("timestamp") or item.get("created_at") or item.get("attempted_at"))
        acc = _record_accuracy(item)
        events_by_topic[topic].append({
            "timestamp": ts,
            "accuracy": acc,
            "is_correct": item.get("is_correct"),
            "difficulty": str(item.get("difficulty") or "medium").lower(),
            "misconception": item.get("misconception"),
            "lesson_id": item.get("lesson_id"),
            "raw": item,
        })

    for rev in revisions:
        topic = _extract_topic(rev)
        ts = parse_timestamp(rev.get("timestamp") or rev.get("completed_at"))
        revisions_by_topic[topic].append({
            "timestamp": ts,
            "outcome": rev.get("outcome", "completed"),
            "accuracy": _record_accuracy(rev),
        })

    for iv in interventions:
        topic = _extract_topic(iv)
        interventions_by_topic[topic].append(iv)

    for rec in progress:
        topic = _extract_topic(rec)
        if topic not in events_by_topic and topic not in revisions_by_topic:
            events_by_topic[topic] = []

    all_topics = sorted(set(events_by_topic) | set(revisions_by_topic) | set(interventions_by_topic))
    concept_profiles: list[dict[str, Any]] = []
    state_counts: dict[str, int] = {state: 0 for state in LONGITUDINAL_STATES}

    for topic in all_topics:
        topic_events = sorted(
            events_by_topic.get(topic, []),
            key=lambda e: e["timestamp"] or datetime.min.replace(tzinfo=timezone.utc),
        )
        topic_revs = sorted(
            revisions_by_topic.get(topic, []),
            key=lambda r: r["timestamp"] or datetime.min.replace(tzinfo=timezone.utc),
        )

        accuracies = [e["accuracy"] for e in topic_events if e["accuracy"] is not None]
        attempt_count = len(topic_events)
        overall_acc = (sum(accuracies) / len(accuracies)) if accuracies else 0.0

        if len(accuracies) >= 2:
            mid = max(1, len(accuracies) // 2)
            earlier_acc = sum(accuracies[:mid]) / len(accuracies[:mid])
            recent_acc = sum(accuracies[mid:]) / len(accuracies[mid:])
        elif len(accuracies) == 1:
            earlier_acc = None
            recent_acc = accuracies[0]
        else:
            earlier_acc = None
            recent_acc = 0.0

        timestamps = [e["timestamp"] for e in topic_events if e["timestamp"] is not None]
        rev_timestamps = [r["timestamp"] for r in topic_revs if r["timestamp"] is not None]
        all_ts = sorted(timestamps + rev_timestamps)
        last_ts = all_ts[-1] if all_ts else None
        days_since_last = max(0.0, (ref_dt - last_ts).total_seconds() / 86400.0) if last_ts else None

        inter_attempt_gaps: list[float] = []
        for idx in range(1, len(timestamps)):
            gap = max(0.0, (timestamps[idx] - timestamps[idx - 1]).total_seconds() / 86400.0)
            inter_attempt_gaps.append(round(gap, 2))

        repeated_mistakes = sum(
            1
            for e in topic_events
            if (e["accuracy"] is not None and e["accuracy"] < 0.5) or e["is_correct"] is False
        )
        misconception_tags = sorted({str(e["misconception"]) for e in topic_events if e.get("misconception")})
        successful_revisions = sum(
            1
            for r in topic_revs
            if r.get("outcome") in ("passed", "completed", "improved")
            or (r.get("accuracy") is not None and r["accuracy"] >= 0.7)
        )

        state, evidence = _classify_longitudinal_state(
            attempt_count=attempt_count,
            overall_accuracy=overall_acc,
            earlier_accuracy=earlier_acc,
            recent_accuracy=recent_acc,
            days_since_last=days_since_last,
            repeated_mistakes=repeated_mistakes,
            revision_count=len(topic_revs),
        )
        state_counts[state] += 1

        if attempt_count < 2 or earlier_acc is None:
            trend = "insufficient_data"
        elif recent_acc - earlier_acc >= 0.10:
            trend = "improving"
        elif earlier_acc - recent_acc >= 0.10:
            trend = "declining"
        else:
            trend = "stable"

        concept_profiles.append({
            "topic": topic,
            "state": state,
            "attempt_count": attempt_count,
            "revision_count": len(topic_revs),
            "successful_revisions": successful_revisions,
            "intervention_count": len(interventions_by_topic.get(topic, [])),
            "overall_accuracy_percent": round(overall_acc * 100, 1),
            "earlier_accuracy_percent": round(earlier_acc * 100, 1) if earlier_acc is not None else None,
            "recent_accuracy_percent": round(recent_acc * 100, 1),
            "mastery_trend": trend,
            "days_since_last_activity": round(days_since_last, 2) if days_since_last is not None else None,
            "last_activity_at": last_ts.isoformat() if last_ts else None,
            "inter_attempt_gap_days": inter_attempt_gaps,
            "repeated_mistakes": repeated_mistakes,
            "misconception_tags": misconception_tags,
            "evidence": evidence,
        })

    return {
        "reference_time": ref_dt.isoformat(),
        "concept_profiles": concept_profiles,
        "state_summary": state_counts,
        "base_learner_profile": base_profile,
        "total_concepts_tracked": len(concept_profiles),
    }
