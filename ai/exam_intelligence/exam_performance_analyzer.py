"""Mock examination performance analyzer explaining where and why marks were lost."""

from __future__ import annotations

from collections import defaultdict
from typing import Any


def analyze_mock_exam_performance(
    questions_with_answers: list[dict[str, Any]],
    submitted_answers: dict[str, str],
    *,
    syllabus_data: dict[str, Any] | None = None,
    retention_predictions: dict[str, Any] | None = None,
    time_spent_minutes: float | None = None,
) -> dict[str, Any]:
    """Grade a mock exam and produce topic, category, chapter, and retention insights."""
    if not questions_with_answers:
        return {
            "total_marks_obtained": 0,
            "total_marks": 0,
            "percentage": 0.0,
            "topic_performance": {},
            "question_type_performance": {},
            "chapter_performance": {},
            "strong_chapters": [],
            "weak_chapters": [],
            "retention_related_errors": [],
            "loss_explanations": [],
            "time_spent_minutes": time_spent_minutes,
        }

    topic_to_chapter: dict[str, str] = {}
    if syllabus_data:
        for t in syllabus_data.get("topics", []):
            topic_to_chapter[t["topic"].strip().lower()] = t["chapter"]

    risk_by_topic: dict[str, float] = {}
    if retention_predictions:
        for p in retention_predictions.get("predictions", []):
            if p.get("forgetting_risk") is not None:
                risk_by_topic[p["topic"].strip().lower()] = float(p["forgetting_risk"])

    obtained = 0
    total_marks = 0
    topic_stats: dict[str, dict[str, int]] = defaultdict(lambda: {"correct": 0, "total": 0})
    cat_stats: dict[str, dict[str, int]] = defaultdict(lambda: {"correct": 0, "total": 0})
    chapter_stats: dict[str, dict[str, int]] = defaultdict(lambda: {"correct": 0, "total": 0})
    loss_explanations: list[dict[str, Any]] = []
    retention_errors: list[str] = []

    for q in questions_with_answers:
        qid = str(q.get("question_id") or q.get("id") or "")
        marks = int(q.get("marks") or 1)
        total_marks += marks
        topic = str(q.get("topic") or "General")
        cat = str(q.get("cognitive_category") or "Understanding")
        chapter = topic_to_chapter.get(topic.strip().lower(), "General")

        expected = str(q.get("correct_answer") or "").strip()
        given = str(submitted_answers.get(qid, "")).strip()
        is_correct = bool(expected) and given.lower() == expected.lower()

        topic_stats[topic]["total"] += 1
        cat_stats[cat]["total"] += 1
        chapter_stats[chapter]["total"] += 1

        if is_correct:
            obtained += marks
            topic_stats[topic]["correct"] += 1
            cat_stats[cat]["correct"] += 1
            chapter_stats[chapter]["correct"] += 1
        else:
            risk = risk_by_topic.get(topic.strip().lower())
            is_retention_gap = risk is not None and risk >= 0.30
            if is_retention_gap and topic not in retention_errors:
                retention_errors.append(topic)
            loss_explanations.append({
                "question_id": qid,
                "topic": topic,
                "chapter": chapter,
                "cognitive_category": cat,
                "submitted_answer": given or "(unanswered)",
                "correct_answer": expected,
                "reason": q.get("explanation") or f"Incorrect response on {topic}.",
                "retention_related": is_retention_gap,
            })

    def _finalize(bucket: dict[str, dict[str, int]]) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for key, vals in bucket.items():
            pct = round((vals["correct"] / vals["total"]) * 100.0, 1) if vals["total"] else 0.0
            out[key] = {**vals, "accuracy_percent": pct}
        return out

    chapter_perf = _finalize(chapter_stats)
    strong_chapters = [ch for ch, s in chapter_perf.items() if s["accuracy_percent"] >= 75.0]
    weak_chapters = [ch for ch, s in chapter_perf.items() if s["accuracy_percent"] < 60.0]

    return {
        "total_marks_obtained": obtained,
        "total_marks": total_marks,
        "percentage": round((obtained / total_marks) * 100.0, 1) if total_marks else 0.0,
        "topic_performance": _finalize(topic_stats),
        "question_type_performance": _finalize(cat_stats),
        "chapter_performance": chapter_perf,
        "strong_chapters": strong_chapters,
        "weak_chapters": weak_chapters,
        "retention_related_errors": retention_errors,
        "loss_explanations": loss_explanations,
        "time_spent_minutes": time_spent_minutes,
    }
