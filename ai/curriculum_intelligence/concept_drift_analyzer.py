"""Feature 2B — Concept Drift Analyzer Across Curriculum Versions & Resource Revisions."""

from __future__ import annotations

from typing import Any

from ai.curriculum_intelligence.concept_consistency_detector import detect_concept_consistency


def analyze_concept_drift(
    *,
    previous_resources: list[dict[str, Any]],
    current_resources: list[dict[str, Any]],
) -> dict[str, Any]:
    """Detect conceptual drift, outdated terminology, formula/unit shifts, and definition changes."""
    tagged_prev: list[dict[str, Any]] = []
    for r in previous_resources:
        if isinstance(r, dict):
            tagged_prev.append({**r, "resource_type": "previous_curriculum", "is_authoritative": False})

    tagged_curr: list[dict[str, Any]] = []
    for r in current_resources:
        if isinstance(r, dict):
            # Preserve explicit authority flag if set; do not fabricate authority
            tagged_curr.append(dict(r))

    consistency = detect_concept_consistency(resources=tagged_prev + tagged_curr)

    prev_by_cid = {str(r.get("concept_id") or r.get("topic") or ""): r for r in tagged_prev if isinstance(r, dict)}
    curr_by_cid = {str(r.get("concept_id") or r.get("topic") or ""): r for r in tagged_curr if isinstance(r, dict)}

    deprecated_concepts = sorted(c for c in prev_by_cid if c and c not in curr_by_cid)
    newly_introduced_concepts = sorted(c for c in curr_by_cid if c and c not in prev_by_cid)

    return {
        "ok": True,
        "drift_issues": consistency["issues"],
        "drift_issue_count": len(consistency["issues"]),
        "deprecated_concepts": deprecated_concepts,
        "newly_introduced_concepts": newly_introduced_concepts,
        "human_review_required": True,
        "auto_overwritten": False,
    }
