"""Evaluates individual peer contributions and overall group understanding."""

from __future__ import annotations

from typing import Any

from ai.assessment_intelligence.subjective_answer_evaluator import evaluate_subjective_answer


def evaluate_group_contributions(
    *,
    topic: str,
    expected_concepts: list[str],
    contributions: list[dict[str, str]],
) -> dict[str, Any]:
    """Evaluate each member individually and compute collective group understanding."""
    if not contributions:
        return {"status": "insufficient_evidence", "individual_evaluations": [], "group_understanding_percent": 0.0}

    individual: list[dict[str, Any]] = []
    covered_by_group: set[str] = set()

    for item in contributions:
        sid = item.get("student_id", "member")
        resp = item.get("response", "")
        ev = evaluate_subjective_answer(
            question=f"Explain your part on {topic}.",
            student_answer=resp,
            key_concepts=expected_concepts,
            max_marks=5.0,
        )
        matched = ev.get("matched_concepts", [])
        covered_by_group.update(matched)
        missing = ev.get("missing_concepts", [])
        individual.append({
            "student_id": sid,
            "marks_awarded": ev.get("marks_awarded"),
            "max_marks": 5.0,
            "matched_concepts": matched,
            "missing_concepts": missing,
            "follow_up_activity": (
                f"Review missing concept(s): {', '.join(missing)}."
                if missing
                else f"Great contribution on {topic}; try a What-If challenge next."
            ),
        })

    group_cov = (len(covered_by_group) / len(expected_concepts) * 100.0) if expected_concepts else 0.0
    group_missing = [c for c in expected_concepts if c not in covered_by_group]

    return {
        "status": "evaluated",
        "topic": topic,
        "individual_evaluations": individual,
        "group_understanding_percent": round(group_cov, 1),
        "group_missing_concepts": group_missing,
        "offline_supported": True,
        "gemini_called": False,
    }
