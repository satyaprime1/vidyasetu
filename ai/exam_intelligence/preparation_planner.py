"""Personalised exam preparation planner grounded in readiness and retention."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from ai.retention_engine.longitudinal_analyzer import parse_timestamp


def generate_preparation_plan(
    *,
    coverage_report: dict[str, Any],
    readiness_report: dict[str, Any],
    prerequisite_plans: dict[str, dict[str, Any]] | None = None,
    revision_schedule: dict[str, Any] | None = None,
    overconfident_blind_spots: list[str] | None = None,
    exam_date: str | datetime | None = None,
    daily_study_minutes: int | None = None,
    reference_time: datetime | str | None = None,
) -> dict[str, Any]:
    """Build an adaptive preparation plan without inventing exam dates or study hours."""
    ref_dt = parse_timestamp(reference_time) or datetime.now(timezone.utc)
    exam_dt = parse_timestamp(exam_date) if exam_date else None
    days_remaining = (
        max(0, (exam_dt.date() - ref_dt.date()).days) if exam_dt is not None else None
    )

    prereq_map = prerequisite_plans or {}
    sched_by_topic = {
        s["topic"].strip().lower(): s
        for s in (revision_schedule or {}).get("schedule", [])
    }

    study_sequence: list[dict[str, Any]] = []
    seen_topics: set[str] = set()

    # 1. Prerequisite concepts needing repair first
    for topic in coverage_report.get("revision_topics", []):
        p_plan = prereq_map.get(topic, {})
        for weak_p in p_plan.get("weak_or_missing_prerequisites", []):
            p_name = weak_p["topic"]
            norm = p_name.strip().lower()
            if norm not in seen_topics:
                seen_topics.add(norm)
                study_sequence.append({
                    "step": len(study_sequence) + 1,
                    "topic": p_name,
                    "phase": "prerequisite_repair",
                    "priority": "high",
                    "activity": "Review prerequisite concept and solve 3 foundational questions.",
                    "reason": weak_p["reason"],
                })

    # 1b. Overconfident blind spots (high confidence despite low accuracy)
    for topic in overconfident_blind_spots or []:
        norm = topic.strip().lower()
        if norm not in seen_topics:
            seen_topics.add(norm)
            study_sequence.append({
                "step": len(study_sequence) + 1,
                "topic": topic,
                "phase": "confidence_recalibration",
                "priority": "high",
                "activity": "Attempt unassisted active-recall questions and verify misconceptions.",
                "reason": f"Overconfidence blind spot detected in {topic} (confidence exceeds actual accuracy).",
            })

    # 2. Revision topics with forgetting risk or weak mastery
    for topic in coverage_report.get("revision_topics", []):
        norm = topic.strip().lower()
        if norm in seen_topics:
            continue
        seen_topics.add(norm)
        sched = sched_by_topic.get(norm, {})
        study_sequence.append({
            "step": len(study_sequence) + 1,
            "topic": topic,
            "phase": "targeted_revision",
            "priority": "high",
            "due_date": sched.get("due_date"),
            "activity": sched.get("recommended_activity") or "Active recall and targeted practice.",
            "reason": sched.get("reason") or f"{topic} requires revision based on assessment/retention evidence.",
        })

    # 3. Unstudied syllabus topics
    for topic in coverage_report.get("unstudied_topics", []):
        norm = topic.strip().lower()
        if norm in seen_topics:
            continue
        seen_topics.add(norm)
        study_sequence.append({
            "step": len(study_sequence) + 1,
            "topic": topic,
            "phase": "new_syllabus_coverage",
            "priority": "medium",
            "activity": "Read downloaded lesson and complete introductory check.",
            "reason": f"{topic} has not been started yet.",
        })

    # 4. Mock examination checkpoint
    mock_rec = (
        "Take a personalized weak-topic mock exam after completing high-priority revisions."
        if coverage_report.get("revision_topics")
        else "Take a full-syllabus timed mock exam to verify exam readiness."
    )

    return {
        "readiness_status": readiness_report.get("readiness_status"),
        "readiness_index": readiness_report.get("readiness_index"),
        "exam_date": exam_dt.date().isoformat() if exam_dt else None,
        "days_until_exam": days_remaining,
        "daily_study_minutes": daily_study_minutes,
        "priority_topics": [s["topic"] for s in study_sequence if s["priority"] == "high"],
        "study_sequence": study_sequence,
        "mock_exam_recommendation": mock_rec,
        "source": "local_preparation_planner",
    }
