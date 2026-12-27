"""Phase 8 — Curriculum Version & Change Impact Engine."""

from __future__ import annotations

from typing import Any


def analyze_curriculum_version_diff(
    *,
    old_curriculum: dict[str, Any],
    new_curriculum: dict[str, Any],
    existing_mappings: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Compare two curriculum versions and identify affected lessons, assessments, and projects."""
    old_outcomes = {str(o["outcome_id"]): o for o in old_curriculum.get("learning_outcomes", []) if isinstance(o, dict)}
    new_outcomes = {str(o["outcome_id"]): o for o in new_curriculum.get("learning_outcomes", []) if isinstance(o, dict)}
    map_by_id = {m["outcome_id"]: m for m in (existing_mappings or []) if isinstance(m, dict)}

    added_ids = sorted(set(new_outcomes) - set(old_outcomes))
    removed_ids = sorted(set(old_outcomes) - set(new_outcomes))
    common_ids = sorted(set(old_outcomes) & set(new_outcomes))

    modified_outcomes: list[dict[str, Any]] = []
    affected_lessons: set[str] = set()
    affected_assessments: set[str] = set()
    affected_activities: set[str] = set()
    affected_projects: set[str] = set()

    def _collect_impacts(oid: str) -> None:
        m = map_by_id.get(oid, {})
        for l in m.get("lessons", []):
            if l.get("resource_id"):
                affected_lessons.add(str(l["resource_id"]))
        for q in m.get("questions", []):
            if q.get("resource_id"):
                affected_assessments.add(str(q["resource_id"]))
        for a in m.get("activities", []):
            if a.get("resource_id"):
                affected_activities.add(str(a["resource_id"]))
        for p in m.get("projects", []):
            if p.get("resource_id"):
                affected_projects.add(str(p["resource_id"]))

    for oid in removed_ids:
        _collect_impacts(oid)

    for oid in common_ids:
        old_o = old_outcomes[oid]
        new_o = new_outcomes[oid]
        old_desc = str(old_o.get("description") or "").strip()
        new_desc = str(new_o.get("description") or "").strip()
        old_concepts = sorted(str(c) for c in (old_o.get("concepts") or []))
        new_concepts = sorted(str(c) for c in (new_o.get("concepts") or []))

        if old_desc != new_desc or old_concepts != new_concepts:
            modified_outcomes.append(
                {
                    "outcome_id": oid,
                    "old_description": old_desc,
                    "new_description": new_desc,
                    "added_concepts": sorted(set(new_concepts) - set(old_concepts)),
                    "removed_concepts": sorted(set(old_concepts) - set(new_concepts)),
                }
            )
            _collect_impacts(oid)

    return {
        "old_version": old_curriculum.get("version"),
        "new_version": new_curriculum.get("version"),
        "is_official_change": bool(new_curriculum.get("is_official", False)),
        "added_outcomes": [new_outcomes[oid] for oid in added_ids],
        "removed_outcomes": [old_outcomes[oid] for oid in removed_ids],
        "modified_outcomes": modified_outcomes,
        "impact_report": {
            "affected_lessons": sorted(affected_lessons),
            "affected_assessments": sorted(affected_assessments),
            "affected_activities_and_labs": sorted(affected_activities),
            "affected_projects": sorted(affected_projects),
            "affected_multimodal_packages": sorted(affected_lessons),
        },
        "old_content_preserved": True,
        "auto_deleted": False,
    }
