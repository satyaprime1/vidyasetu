"""Unified Pedagogical, Consistency, Accessibility & Transfer Recommendation Engine."""

from __future__ import annotations

from typing import Any


def build_pedagogical_recommendations(
    *,
    pedagogical_audit: dict[str, Any] | None = None,
    consistency_report: dict[str, Any] | None = None,
    drift_report: dict[str, Any] | None = None,
    accessibility_audit: dict[str, Any] | None = None,
    resource_equity: dict[str, Any] | None = None,
    transfer_coverage: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Aggregate all Round 11 advanced quality findings into human-reviewed recommendations."""
    recommendations: list[dict[str, Any]] = []

    def _push(
        *,
        category: str,
        issue_type: str,
        target_id: str,
        recommendation: str,
        priority: str,
        source_refs: list[str],
    ) -> None:
        recommendations.append(
            {
                "category": category,
                "issue_type": issue_type,
                "target_id": target_id,
                "recommendation": recommendation,
                "priority": priority,
                "source_references": sorted(set(r for r in source_refs if r)),
                "human_review_required": True,
                "auto_published": False,
            }
        )

    for rec in (pedagogical_audit or {}).get("recommended_improvements", []):
        _push(
            category="pedagogical_quality",
            issue_type=str(rec.get("issue_type") or "pedagogical_issue"),
            target_id=str(rec.get("lesson_id") or ""),
            recommendation=str(rec.get("recommendation") or ""),
            priority="high" if "prerequisite" in str(rec.get("issue_type")) or "scaffolding" in str(rec.get("issue_type")) else "medium",
            source_refs=[str(rec.get("source_ref") or "")],
        )

    for issue in (consistency_report or {}).get("issues", []):
        _push(
            category="concept_consistency",
            issue_type=str(issue.get("inconsistency_type") or "consistency_issue"),
            target_id=str(issue.get("concept_id") or ""),
            recommendation=str(issue.get("suggested_correction") or ""),
            priority=str(issue.get("severity") or "high"),
            source_refs=list(issue.get("source_references") or []),
        )

    for issue in (drift_report or {}).get("drift_issues", []):
        _push(
            category="concept_drift",
            issue_type=str(issue.get("inconsistency_type") or "concept_drift"),
            target_id=str(issue.get("concept_id") or ""),
            recommendation=str(issue.get("suggested_correction") or ""),
            priority=str(issue.get("severity") or "medium"),
            source_refs=list(issue.get("source_references") or []),
        )

    for rec in (accessibility_audit or {}).get("recommendations", []):
        _push(
            category="accessibility",
            issue_type=str(rec.get("issue_type") or "accessibility_issue"),
            target_id=str(rec.get("resource_id") or ""),
            recommendation=str(rec.get("recommendation") or ""),
            priority="medium",
            source_refs=[str(rec.get("source_ref") or "")],
        )

    for rec in (resource_equity or {}).get("recommendations", []):
        _push(
            category="resource_equity",
            issue_type=str(rec.get("issue_type") or "resource_equity_issue"),
            target_id=str(rec.get("resource_id") or ""),
            recommendation=str(rec.get("recommendation") or ""),
            priority="high",
            source_refs=[str(rec.get("source_ref") or "")],
        )

    for rep in (transfer_coverage or {}).get("outcome_transfer_reports", []):
        if rep.get("recall_only_detected") or rep.get("missing_application_opportunities"):
            oid = str(rep.get("learning_outcome", {}).get("outcome_id") or "")
            recs = rep.get("recommended_activities") or []
            summary = "; ".join(str(r.get("suggestion") or "") for r in recs[:3])
            if summary:
                _push(
                    category="outcome_transfer_coverage",
                    issue_type="recall_only_or_missing_transfer" if rep.get("recall_only_detected") else "partial_transfer_coverage",
                    target_id=oid,
                    recommendation=summary,
                    priority="high" if rep.get("recall_only_detected") else "medium",
                    source_refs=list(rep.get("evidence_references") or []),
                )

    return {
        "total_recommendations": len(recommendations),
        "recommendations": recommendations,
        "all_require_human_review": True,
        "auto_published": False,
    }
