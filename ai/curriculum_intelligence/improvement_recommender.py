"""Phase 9 — Educational Content Improvement Recommendation Engine."""

from __future__ import annotations

from typing import Any


def generate_content_improvements(
    *,
    coverage_report: dict[str, Any],
    assessment_alignment: dict[str, Any] | None = None,
    consistency_audits: list[dict[str, Any]] | None = None,
    multilingual_checks: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Generate human-reviewed improvement recommendations from detected curriculum gaps."""
    recommendations: list[dict[str, Any]] = []

    def _add(problem: str, evidence: str, outcome_id: str, suggestion: str, justification: str, confidence: float) -> None:
        recommendations.append(
            {
                "identified_problem": problem,
                "source_evidence": evidence,
                "affected_learning_outcome": outcome_id,
                "suggested_improvement": suggestion,
                "educational_justification": justification,
                "confidence": round(confidence, 2),
                "human_review_required": True,
                "auto_published": False,
            }
        )

    for rep in coverage_report.get("outcome_reports", []):
        oid = str(rep.get("outcome_id") or "")
        for gap in rep.get("gaps", []):
            low = gap.lower()
            if "no supporting lesson" in low:
                _add(
                    "Missing lesson explanation",
                    f"Coverage status={rep['status']}: {gap}",
                    oid,
                    "Add a missing concept explanation and bilingual summary for this outcome.",
                    "Students require structured instruction before practice or assessment.",
                    0.90,
                )
            elif "no corresponding assessment" in low:
                _add(
                    "Missing assessment coverage",
                    f"Coverage status={rep['status']}: {gap}",
                    oid,
                    "Add an assessment for the uncovered learning outcome.",
                    "Verifies whether students actually achieved the target outcome.",
                    0.88,
                )
            elif "practical outcome" in low:
                _add(
                    "Missing practical activity",
                    f"Coverage status={rep['status']}: {gap}",
                    oid,
                    "Include a practical activity or virtual lab experiment.",
                    "Practical outcomes require hands-on or simulated application.",
                    0.85,
                )
            elif "prerequisite" in low:
                _add(
                    "Missing prerequisite lesson coverage",
                    f"Coverage status={rep['status']}: {gap}",
                    oid,
                    "Provide a prerequisite lesson before teaching the dependent concept.",
                    "Prevents conceptual gaps from propagating downstream.",
                    0.87,
                )

    for alert in (assessment_alignment or {}).get("memorisation_only_alerts", []):
        _add(
            "Assessment tests only memorisation",
            f"Expected {alert['expected']} cognitive level",
            str(alert["outcome_id"]),
            str(alert["proposal"]),
            "Aligns assessment difficulty and cognitive demand with the stated learning outcome.",
            0.86,
        )

    for audit in consistency_audits or []:
        if not audit.get("consistent", True):
            oid = str(audit.get("outcome_id") or "")
            for issue in audit.get("issues", []):
                _add(
                    f"Multimodal content inconsistency ({issue.get('issue')})",
                    f"Format={issue.get('format')}",
                    oid,
                    "Review and align explanation/diagram/activity against the approved curriculum reference.",
                    "Eliminates contradictory or off-topic educational materials.",
                    0.84,
                )

    for ml in multilingual_checks or []:
        if not ml.get("aligned", True):
            _add(
                "Telugu-English curriculum misalignment",
                "; ".join(ml.get("issues", [])),
                str(ml.get("outcome_id") or ""),
                "Add or correct the Telugu explanation using curated scientific terminology.",
                "Preserves conceptual accuracy across Telugu and English mediums.",
                0.85,
            )

    return {
        "recommendation_count": len(recommendations),
        "recommendations": recommendations,
        "all_require_human_review": True,
    }
