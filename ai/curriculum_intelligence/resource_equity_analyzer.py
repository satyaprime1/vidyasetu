"""Feature 3B — AI Resource Equity & Offline Accessibility Analyzer."""

from __future__ import annotations

import re
from typing import Any

from ai.experiential_learning.simulation_registry import SIMULATION_SPECS
from ai.project_learning.budget_validator import validate_project_budget
from ai.project_learning.project_safety_auditor import audit_project_safety
from ai.project_learning.resource_validator import validate_project_resources

_ONLINE_DEPENDENCY_RE = re.compile(
    r"(https?://|youtube\.com|youtu\.be|google\s+forms|online\s+only|requires\s+internet|cloud\s+simulator)",
    re.I,
)


def _find_matching_simulation(topic_or_concepts: list[str]) -> list[dict[str, str]]:
    tokens = {t.strip().lower() for t in topic_or_concepts if t}
    matches: list[dict[str, str]] = []
    for sim_id, spec in SIMULATION_SPECS.items():
        sim_topic = str(spec.get("topic") or "").lower()
        sim_title = str(spec.get("title") or "").lower()
        if any(tok in sim_topic or tok in sim_title or sim_topic in tok for tok in tokens):
            matches.append({"simulation_id": sim_id, "title": str(spec["title"]), "offline_compatible": True})
    return matches


def analyze_resource_equity(
    *,
    activities: list[dict[str, Any]] | None = None,
    projects: list[dict[str, Any]] | None = None,
    available_resources: list[str] | None = None,
    unavailable_resources: list[str] | None = None,
    max_budget: float | None = None,
    verified_pricing: dict[str, float] | None = None,
    offline_only: bool = True,
    adult_supervision: bool = False,
) -> dict[str, Any]:
    """Audit activities and projects strictly against explicitly supplied resource/offline constraints."""
    issues: list[dict[str, Any]] = []
    recommendations: list[dict[str, Any]] = []
    source_references: list[str] = []

    all_items: list[tuple[str, dict[str, Any]]] = []
    for a in activities or []:
        if isinstance(a, dict):
            all_items.append(("activity", a))
    for p in projects or []:
        if isinstance(p, dict):
            all_items.append(("project", p))

    for kind, item in all_items:
        rid = str(item.get("experiment_id") or item.get("project_id") or item.get("id") or "resource_item")
        sref = str(item.get("source_ref") or f"{rid}:spec")
        source_references.append(sref)
        title = str(item.get("title") or rid)
        desc = str(item.get("description") or item.get("instructions") or "")
        req_comps = [str(c) for c in (item.get("required_components") or item.get("materials") or []) if c]
        concepts = [str(c) for c in (item.get("concepts") or []) if c]
        if item.get("topic"):
            concepts.append(str(item["topic"]))

        # 1. Unavailable equipment check (only against explicitly supplied constraints)
        if req_comps and (available_resources is not None or unavailable_resources is not None):
            res_check = validate_project_resources(
                req_comps,
                available_resources=available_resources,
                unavailable_resources=unavailable_resources,
            )
            if res_check["resource_status"] == "missing_resources":
                sims = _find_matching_simulation(concepts)
                issues.append(
                    {
                        "resource_id": rid,
                        "kind": kind,
                        "issue_type": "unavailable_equipment",
                        "missing_components": res_check["missing_components"],
                        "description": f"{kind.title()} '{title}' requires unavailable equipment: {', '.join(res_check['missing_components'])}.",
                        "source_ref": sref,
                    }
                )
                alt_parts: list[str] = []
                if res_check.get("alternative_components"):
                    alt_parts.append(f"Low-cost substitutes: {res_check['alternative_components']}")
                if sims:
                    alt_parts.append(f"Offline Virtual Lab simulation(s): {[s['simulation_id'] for s in sims]}")
                if not alt_parts:
                    alt_parts.append("Use an offline Virtual Lab simulation or paper/cardboard low-cost model.")
                recommendations.append(
                    {
                        "resource_id": rid,
                        "issue_type": "unavailable_equipment",
                        "recommendation": "; ".join(alt_parts),
                        "simulation_alternatives": sims,
                        "source_ref": sref,
                        "human_review_required": True,
                    }
                )

        # 2. Budget constraint check (only if max_budget is explicitly supplied)
        if req_comps and max_budget is not None:
            budget_check = validate_project_budget(
                req_comps,
                student_budget=max_budget,
                verified_pricing=verified_pricing,
            )
            if budget_check["budget_status"] == "over_budget":
                issues.append(
                    {
                        "resource_id": rid,
                        "kind": kind,
                        "issue_type": "exceeds_supplied_budget",
                        "description": budget_check["note"],
                        "source_ref": sref,
                    }
                )
                recommendations.append(
                    {
                        "resource_id": rid,
                        "issue_type": "exceeds_supplied_budget",
                        "recommendation": "Replace costly components with low-cost household/recycled alternatives or use an offline simulation.",
                        "source_ref": sref,
                        "human_review_required": True,
                    }
                )

        # 3. Safety check (reuse project_safety_auditor)
        safety_spec = {
            "title": title,
            "description": desc,
            "required_components": req_comps,
            "adult_supervision": adult_supervision or bool(item.get("adult_supervision")),
        }
        safety = audit_project_safety(safety_spec)
        if safety["safety_status"] in ("unsafe_rejected", "uncertain_review_required"):
            issues.append(
                {
                    "resource_id": rid,
                    "kind": kind,
                    "issue_type": "safety_resource_constraint",
                    "safety_status": safety["safety_status"],
                    "description": "; ".join(h["reason"] for h in safety["hazards"]),
                    "source_ref": sref,
                }
            )
            recommendations.append(
                {
                    "resource_id": rid,
                    "issue_type": "safety_resource_constraint",
                    "recommendation": "Substitute with a safe low-voltage (<=9V DC) activity or offline Virtual Lab simulation.",
                    "source_ref": sref,
                    "human_review_required": True,
                }
            )

        # 4. Offline connectivity check
        requires_net = bool(item.get("requires_internet")) or bool(_ONLINE_DEPENDENCY_RE.search(desc))
        if offline_only and requires_net:
            sims = _find_matching_simulation(concepts)
            issues.append(
                {
                    "resource_id": rid,
                    "kind": kind,
                    "issue_type": "requires_continuous_internet",
                    "description": f"{kind.title()} '{title}' depends on online connectivity in an offline-first environment.",
                    "source_ref": sref,
                }
            )
            recommendations.append(
                {
                    "resource_id": rid,
                    "issue_type": "requires_continuous_internet",
                    "recommendation": (
                        f"Use offline-compatible Virtual Lab ({[s['simulation_id'] for s in sims]}) or bundled local notes."
                        if sims
                        else "Bundle local offline text, diagrams, and self-contained exercises instead of external URLs."
                    ),
                    "simulation_alternatives": sims,
                    "source_ref": sref,
                    "human_review_required": True,
                }
            )

    return {
        "ok": True,
        "assumes_socioeconomic_background": False,
        "assumes_personal_abilities": False,
        "offline_only_constraint": offline_only,
        "equity_issues_count": len(issues),
        "issues": issues,
        "recommendations": recommendations,
        "supporting_source_references": sorted(set(source_references)),
    }
