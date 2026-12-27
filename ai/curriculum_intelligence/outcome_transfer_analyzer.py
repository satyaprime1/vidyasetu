"""Feature 4 — AI Learning Outcome Transfer Coverage Analyzer."""

from __future__ import annotations

import re
from typing import Any

from ai.cognitive_engine.concept_graph import ConceptGraph, build_class8_curriculum_graph
from ai.curriculum_intelligence.assessment_alignment import BLOOM_LEVELS, _map_to_bloom
from ai.experiential_learning.simulation_registry import SIMULATION_SPECS
from ai.project_learning.concept_project_mapper import _SAFE_PROJECT_CATALOG

_TRANSFER_LEVELS: tuple[str, ...] = ("Applying", "Analysing", "Evaluating", "Creating")


def _normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s]", "", text.lower())).strip()


def _infer_activity_bloom(item: dict[str, Any], default_level: str) -> str:
    explicit = str(item.get("cognitive_level") or item.get("bloom_level") or "").strip()
    if explicit in BLOOM_LEVELS:
        return explicit
    blob = f"{item.get('title', '')} {item.get('description', '')}".lower()
    if any(k in blob for k in ("design", "build", "construct", "create", "prototype")):
        return "Creating"
    if any(k in blob for k in ("evaluate", "justify", "critique", "compare")):
        return "Evaluating"
    if any(k in blob for k in ("analyse", "analyze", "investigate", "troubleshoot", "diagnose", "experiment")):
        return "Analysing"
    if any(k in blob for k in ("calculate", "solve", "apply", "measure", "circuit", "simulate")):
        return "Applying"
    return default_level


def _recommend_transfer_activities(concepts: list[str], outcome_desc: str) -> list[dict[str, Any]]:
    tokens = {c.lower() for c in concepts if c} | {w.strip(".,").lower() for w in outcome_desc.split() if len(w) > 3}
    recs: list[dict[str, Any]] = []

    # 1. Numerical / real-world scenario recommendation
    c_label = ", ".join(concepts) if concepts else "the target concept"
    recs.append(
        {
            "activity_type": "numerical_problem",
            "target_bloom_level": "Applying",
            "suggestion": f"Add a multi-step numerical problem applying {c_label} to a new circuit or real-world case.",
        }
    )
    recs.append(
        {
            "activity_type": "real_world_scenario",
            "target_bloom_level": "Analysing",
            "suggestion": f"Add a real-world troubleshooting scenario (e.g., household circuit or torch fault) involving {c_label}.",
        }
    )

    # 2. Virtual Lab simulation from SIMULATION_SPECS
    for sim_id, spec in SIMULATION_SPECS.items():
        sim_topic = str(spec.get("topic") or "").lower()
        sim_title = str(spec.get("title") or "").lower()
        if any(t in sim_topic or t in sim_title or sim_topic in t for t in tokens):
            recs.append(
                {
                    "activity_type": "virtual_experiment",
                    "simulation_id": sim_id,
                    "target_bloom_level": "Analysing",
                    "suggestion": f"Link offline Virtual Lab experiment '{spec['title']}' ({sim_id}).",
                }
            )

    # 3. Practical project from _SAFE_PROJECT_CATALOG
    for proj in _SAFE_PROJECT_CATALOG:
        proj_blob = f"{proj.get('topic', '')} {proj.get('title', '')} {' '.join(proj.get('concepts', []))}".lower()
        if any(t in proj_blob for t in tokens):
            recs.append(
                {
                    "activity_type": "practical_project",
                    "project_id": proj["project_id"],
                    "target_bloom_level": "Creating",
                    "suggestion": f"Include low-cost practical project '{proj['title']}' ({proj['project_id']}).",
                }
            )

    return recs


def analyze_outcome_transfer_coverage(
    *,
    learning_outcomes: list[dict[str, Any]],
    outcome_mappings: list[dict[str, Any]],
    lessons: list[dict[str, Any]] | None = None,
    activities: list[dict[str, Any]] | None = None,
    questions: list[dict[str, Any]] | None = None,
    projects: list[dict[str, Any]] | None = None,
    graph: ConceptGraph | None = None,
) -> dict[str, Any]:
    """Evaluate whether each learning outcome has valid application & transfer-learning opportunities."""
    cg = graph or build_class8_curriculum_graph()
    map_by_id = {m["outcome_id"]: m for m in outcome_mappings if isinstance(m, dict)}

    lesson_by_id = {str(l.get("id") or ""): l for l in (lessons or []) if isinstance(l, dict)}
    act_by_id = {str(a.get("experiment_id") or a.get("id") or ""): a for a in (activities or []) if isinstance(a, dict)}
    q_by_id = {str(q.get("id") or ""): q for q in (questions or []) if isinstance(q, dict)}
    proj_by_id = {str(p.get("project_id") or p.get("id") or ""): p for p in (projects or []) if isinstance(p, dict)}

    outcome_reports: list[dict[str, Any]] = []

    for lo in learning_outcomes:
        lo_id = str(lo.get("outcome_id") or "")
        desc = str(lo.get("description") or "")
        expected_cog = str(lo.get("expected_cognitive_level") or "Applying")
        concepts = [str(c) for c in (lo.get("concepts") or []) if c]
        if not concepts:
            concepts = [cname for cname in cg.nodes if cname.lower() in desc.lower()]

        mapping = map_by_id.get(lo_id, {})
        coverage: dict[str, list[str]] = {lvl: [] for lvl in BLOOM_LEVELS}
        existing_resources: list[dict[str, Any]] = []
        evidence_refs: list[str] = []
        if lo.get("source_ref"):
            evidence_refs.append(str(lo["source_ref"]))

        seen_signatures: set[str] = set()
        duplicate_resources: list[str] = []
        invalid_mappings: list[str] = []

        def _register(res_type: str, mapped_entry: dict[str, Any], full_item: dict[str, Any], bloom: str) -> None:
            rid = str(mapped_entry.get("resource_id") or "")
            if mapped_entry.get("uncertain_review_required"):
                invalid_mappings.append(rid)
                return
            title_or_q = str(full_item.get("question") or full_item.get("title") or mapped_entry.get("title") or rid)
            sig = f"{res_type}:{_normalize_text(title_or_q)}"
            if sig in seen_signatures:
                duplicate_resources.append(rid)
                return
            seen_signatures.add(sig)
            coverage[bloom].append(rid)
            sref = mapped_entry.get("source_ref") or full_item.get("source_ref")
            if sref:
                evidence_refs.append(str(sref))
            existing_resources.append(
                {
                    "resource_id": rid,
                    "resource_type": res_type,
                    "cognitive_level": bloom,
                    "source_ref": sref,
                }
            )

        for ml in mapping.get("lessons", []):
            full = lesson_by_id.get(str(ml.get("resource_id") or ""), {})
            explicit = str(full.get("cognitive_level") or full.get("bloom_level") or "").strip()
            bloom = explicit if explicit in BLOOM_LEVELS else "Understanding"
            _register("lesson", ml, full, bloom)

        for mq in mapping.get("questions", []):
            rid = str(mq.get("resource_id") or "")
            full = q_by_id.get(rid, {})
            q_text = str(full.get("question") or mq.get("title") or "")
            diff = str(full.get("difficulty") or "medium").lower()
            bloom = _map_to_bloom(q_text, diff)
            _register("question", mq, full, bloom)

        for ma in mapping.get("activities", []):
            full = act_by_id.get(str(ma.get("resource_id") or ""), {})
            bloom = _infer_activity_bloom(full, "Applying")
            _register("activity", ma, full, bloom)

        for mp in mapping.get("projects", []):
            full = proj_by_id.get(str(mp.get("resource_id") or ""), {})
            bloom = _infer_activity_bloom(full, "Creating")
            _register("project", mp, full, bloom)

        transfer_count = sum(len(coverage[lvl]) for lvl in _TRANSFER_LEVELS)
        recall_only = (len(coverage["Remembering"]) + len(coverage["Understanding"]) > 0) and transfer_count == 0

        missing_opportunities: list[str] = []
        if not coverage["Applying"]:
            missing_opportunities.append("Applying (numerical or real-world problem solving)")
        if not coverage["Analysing"]:
            missing_opportunities.append("Analysing (virtual experiment or fault-diagnosis scenario)")
        if not coverage["Creating"] and not coverage["Evaluating"]:
            missing_opportunities.append("Evaluating/Creating (practical project or design task)")

        has_transfer = transfer_count > 0
        recommended_activities = _recommend_transfer_activities(concepts, desc) if not has_transfer or missing_opportunities else []

        uncertainty_reason: str | None = None
        confidence = 0.88
        if invalid_mappings:
            confidence = 0.65
            uncertainty_reason = f"Excluded {len(invalid_mappings)} weak/uncertain resource mapping(s) from transfer credit: {invalid_mappings}."
        elif not existing_resources:
            confidence = 0.55
            uncertainty_reason = "No valid mapped resources found for this learning outcome."

        outcome_reports.append(
            {
                "learning_outcome": {
                    "outcome_id": lo_id,
                    "description": desc,
                    "expected_cognitive_level": expected_cog,
                },
                "existing_supporting_resources": existing_resources,
                "cognitive_level_coverage": {lvl: {"count": len(ids), "resource_ids": ids} for lvl, ids in coverage.items()},
                "recall_only_detected": recall_only,
                "has_transfer_opportunity": has_transfer,
                "duplicate_resources_excluded": duplicate_resources,
                "invalid_mappings_excluded": invalid_mappings,
                "missing_application_opportunities": missing_opportunities,
                "recommended_activities": recommended_activities,
                "evidence_references": sorted(set(evidence_refs)),
                "confidence": round(confidence, 2),
                "uncertainty_reason": uncertainty_reason,
            }
        )

    recall_only_outcomes = [r["learning_outcome"]["outcome_id"] for r in outcome_reports if r["recall_only_detected"]]
    return {
        "ok": True,
        "total_outcomes": len(outcome_reports),
        "outcomes_with_transfer_coverage": sum(1 for r in outcome_reports if r["has_transfer_opportunity"]),
        "recall_only_outcomes": recall_only_outcomes,
        "outcome_transfer_reports": outcome_reports,
    }
