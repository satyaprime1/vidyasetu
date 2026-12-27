"""Type-specific consistency checks for explanations, questions, marking, and plans."""

from __future__ import annotations

from typing import Any

VALID_RESPONSE_TYPES = (
    "explanation",
    "question",
    "marking",
    "prediction",
    "recommendation",
)


def check_marking_consistency(
    *,
    marks_awarded: float | None,
    max_marks: float,
    explanation: str,
    concept_coverage: float | None = None,
) -> dict[str, Any]:
    """Verify consistency between awarded marks, concept coverage, and explanation."""
    issues: list[str] = []
    if marks_awarded is None:
        return {"consistent": False, "issues": ["Marks awarded is None."]}

    if marks_awarded < 0 or marks_awarded > max_marks:
        issues.append(f"Awarded marks ({marks_awarded}) out of bounds [0, {max_marks}].")

    ratio = marks_awarded / max_marks if max_marks > 0 else 0.0
    lower_exp = (explanation or "").lower()

    if ratio >= 0.85 and any(w in lower_exp for w in ("missing", "needs improvement", "incorrect")):
        issues.append("High marks awarded despite negative/missing-concept explanation.")
    if ratio == 0.0 and any(w in lower_exp for w in ("strong answer", "fully correct", "all concepts")):
        issues.append("Zero marks awarded despite positive explanation.")
    if concept_coverage is not None and abs(ratio - concept_coverage) > 0.35:
        issues.append(
            f"Awarded mark ratio ({round(ratio, 2)}) diverges from concept coverage ({round(concept_coverage, 2)})."
        )

    return {
        "consistent": len(issues) == 0,
        "issues": issues,
    }


def check_response_consistency(response_type: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Apply response-type-specific structural and logical consistency rules."""
    rtype = str(response_type or "").strip().lower()
    issues: list[str] = []

    if rtype == "explanation":
        if not str(payload.get("response") or "").strip():
            issues.append("Explanation text is empty.")
    elif rtype == "question":
        opts = payload.get("options") or []
        ans = payload.get("correct_answer")
        if len(opts) != 4:
            issues.append("MCQ must have exactly 4 options.")
        if ans and ans not in opts:
            issues.append("Correct answer is not present in options.")
    elif rtype == "marking":
        m_check = check_marking_consistency(
            marks_awarded=payload.get("marks_awarded"),
            max_marks=float(payload.get("max_marks") or 1.0),
            explanation=str(payload.get("feedback") or ""),
            concept_coverage=payload.get("concept_coverage"),
        )
        issues.extend(m_check["issues"])
    elif rtype == "prediction":
        if payload.get("cold_start") and payload.get("confidence") == "high":
            issues.append("Cold-start prediction cannot claim high confidence.")
    elif rtype == "recommendation":
        if not payload.get("reason"):
            issues.append("Recommendation must include an explainable reason.")
    else:
        issues.append(f"Unsupported response_type '{response_type}'.")

    return {
        "response_type": rtype,
        "consistent": len(issues) == 0,
        "issues": issues,
    }
