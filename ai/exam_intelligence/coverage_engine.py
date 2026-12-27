"""Intelligent syllabus coverage classification grounded in longitudinal evidence."""

from __future__ import annotations

from typing import Any

from ai.retention_engine.longitudinal_analyzer import normalize_topic_key

COVERAGE_STATUSES = (
    "Not Started",
    "In Progress",
    "Studied",
    "Requires Revision",
    "Strongly Understood",
)


def _classify_topic_coverage(
    *,
    topic_info: dict[str, Any],
    concept_profile: dict[str, Any] | None,
    prediction: dict[str, Any] | None,
    completed_lessons: set[str],
    started_lessons: set[str],
    weak_or_declining_topics: set[str],
) -> tuple[str, list[str]]:
    """Classify a single topic without assuming lesson completion implies mastery."""
    topic = topic_info["topic"]
    lesson_id = str(topic_info.get("lesson_id") or "").strip().lower()
    chapter = str(topic_info.get("chapter") or "").strip().lower()
    prereqs = topic_info.get("prerequisites", [])

    attempts = int(concept_profile.get("attempt_count") or 0) if concept_profile else 0
    state = concept_profile.get("state") if concept_profile else None
    recent_acc = float(concept_profile.get("recent_accuracy_percent") or 0.0) if concept_profile else 0.0
    forgetting_risk = prediction.get("forgetting_risk") if prediction else None

    lesson_done = lesson_id in completed_lessons or chapter in completed_lessons or topic.lower() in completed_lessons
    lesson_started = lesson_done or lesson_id in started_lessons or chapter in started_lessons or topic.lower() in started_lessons
    weak_prereqs = [p for p in prereqs if p.lower() in weak_or_declining_topics]

    evidence: list[str] = []

    if attempts == 0 and not lesson_started:
        evidence.append("No lesson activity or quiz attempts recorded.")
        return "Not Started", evidence

    if weak_prereqs:
        evidence.append(f"Prerequisite(s) require attention: {', '.join(weak_prereqs)}.")
        return "Requires Revision", evidence

    if state in ("retention_decline", "requires_reassessment"):
        evidence.append(f"Longitudinal state is '{state}' (recent accuracy {recent_acc}%).")
        return "Requires Revision", evidence

    if attempts >= 2 and recent_acc < 65.0:
        evidence.append(f"Low recent accuracy ({recent_acc}%) across {attempts} attempts.")
        return "Requires Revision", evidence

    if forgetting_risk is not None and forgetting_risk >= 0.45:
        evidence.append(f"Elevated forgetting risk ({round(forgetting_risk, 2)}).")
        return "Requires Revision", evidence

    if (
        state == "currently_understood"
        and attempts >= 2
        and recent_acc >= 80.0
        and (forgetting_risk is None or forgetting_risk < 0.30)
    ):
        evidence.append(
            f"Strongly understood ({recent_acc}% recent accuracy, {attempts} attempts)."
        )
        return "Strongly Understood", evidence

    if attempts >= 2 or lesson_done:
        evidence.append(
            f"Topic studied ({attempts} attempt(s), lesson_completed={lesson_done}); needs consolidation for full mastery."
        )
        return "Studied", evidence

    evidence.append(f"In progress ({attempts} attempt(s), lesson_started={lesson_started}).")
    return "In Progress", evidence


def analyze_syllabus_coverage(
    syllabus_data: dict[str, Any],
    *,
    longitudinal_profile: dict[str, Any],
    retention_predictions: dict[str, Any],
    progress_records: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Compute topic-level and chapter-level syllabus coverage."""
    profiles_by_topic = {
        normalize_topic_key(cp["topic"]): cp
        for cp in longitudinal_profile.get("concept_profiles", [])
    }
    preds_by_topic = {
        normalize_topic_key(p["topic"]): p
        for p in retention_predictions.get("predictions", [])
    }

    completed_lessons: set[str] = set()
    started_lessons: set[str] = set()
    for rec in progress_records or []:
        keys = [
            str(rec.get("lesson_id") or "").strip().lower(),
            str(rec.get("lesson_title") or "").strip().lower(),
            str(rec.get("topic") or "").strip().lower(),
        ]
        for k in keys:
            if not k:
                continue
            started_lessons.add(k)
            if rec.get("completed"):
                completed_lessons.add(k)

    weak_or_declining = {
        topic_key
        for topic_key, cp in profiles_by_topic.items()
        if cp.get("state") in ("retention_decline", "requires_reassessment")
        or (cp.get("attempt_count", 0) >= 2 and cp.get("recent_accuracy_percent", 0.0) < 65.0)
    }

    topic_reports: list[dict[str, Any]] = []
    status_counts = {s: 0 for s in COVERAGE_STATUSES}
    chapter_buckets: dict[str, list[dict[str, Any]]] = {}

    for t_info in syllabus_data.get("topics", []):
        norm = t_info["topic"].strip().lower()
        cp = profiles_by_topic.get(norm)
        pred = preds_by_topic.get(norm)
        status, evidence = _classify_topic_coverage(
            topic_info=t_info,
            concept_profile=cp,
            prediction=pred,
            completed_lessons=completed_lessons,
            started_lessons=started_lessons,
            weak_or_declining_topics=weak_or_declining,
        )
        status_counts[status] += 1
        entry = {
            **t_info,
            "status": status,
            "recent_accuracy_percent": cp.get("recent_accuracy_percent") if cp else None,
            "attempt_count": cp.get("attempt_count", 0) if cp else 0,
            "forgetting_risk": pred.get("forgetting_risk") if pred else None,
            "evidence": evidence,
        }
        topic_reports.append(entry)
        chapter_buckets.setdefault(t_info["chapter"], []).append(entry)

    total = len(topic_reports)
    covered = total - status_counts["Not Started"]
    understood = status_counts["Strongly Understood"]

    chapter_summary = []
    for ch_name, items in chapter_buckets.items():
        ch_total = len(items)
        ch_not_started = sum(1 for i in items if i["status"] == "Not Started")
        ch_rev = sum(1 for i in items if i["status"] == "Requires Revision")
        ch_strong = sum(1 for i in items if i["status"] == "Strongly Understood")
        chapter_summary.append({
            "chapter": ch_name,
            "total_topics": ch_total,
            "covered_topics": ch_total - ch_not_started,
            "requires_revision_count": ch_rev,
            "strongly_understood_count": ch_strong,
            "coverage_percent": round(((ch_total - ch_not_started) / ch_total) * 100.0, 1) if ch_total else 0.0,
        })

    return {
        "subject": syllabus_data.get("subject", "Science"),
        "total_topics": total,
        "covered_topics": covered,
        "coverage_percent": round((covered / total) * 100.0, 1) if total else 0.0,
        "strongly_understood_percent": round((understood / total) * 100.0, 1) if total else 0.0,
        "status_counts": status_counts,
        "topic_reports": topic_reports,
        "chapter_summary": chapter_summary,
        "unstudied_topics": [t["topic"] for t in topic_reports if t["status"] == "Not Started"],
        "revision_topics": [t["topic"] for t in topic_reports if t["status"] == "Requires Revision"],
        "strong_topics": [t["topic"] for t in topic_reports if t["status"] == "Strongly Understood"],
    }
