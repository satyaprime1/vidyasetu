"""Privacy and minimum cohort-size validator for aggregate pattern discovery."""

from __future__ import annotations

from typing import Any


def validate_cohort_privacy(
    records: list[dict[str, Any]] | None,
    *,
    min_cohort_size: int = 5,
) -> dict[str, Any]:
    """Enforce k-anonymity minimum cohort size and strip individual student identifiers."""
    rows = records or []
    distinct_students = {
        str(r.get("anon_id") or r.get("student_id") or idx)
        for idx, r in enumerate(rows)
    }

    if len(distinct_students) < max(2, int(min_cohort_size)):
        return {
            "approved": False,
            "status": "insufficient_cohort_size_privacy_guard",
            "cohort_size": len(distinct_students),
            "min_cohort_size": min_cohort_size,
            "sanitized_records": [],
            "reason": f"Cohort size ({len(distinct_students)}) is below privacy threshold ({min_cohort_size}).",
        }

    sanitized = [
        {
            "topic": str(r.get("topic") or "General").strip(),
            "score": r.get("score"),
            "total": r.get("total"),
            "misconception": r.get("misconception"),
            "revision_needed": bool(r.get("revision_needed", False)),
        }
        for r in rows
    ]

    return {
        "approved": True,
        "status": "privacy_validated",
        "cohort_size": len(distinct_students),
        "min_cohort_size": min_cohort_size,
        "sanitized_records": sanitized,
    }
