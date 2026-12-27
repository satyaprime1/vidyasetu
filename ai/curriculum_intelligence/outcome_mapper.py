"""Phase 4 — Learning Outcome Mapping Engine reusing ConceptGraph & Competency Framework."""

from __future__ import annotations

from typing import Any

from ai.cognitive_engine.concept_graph import ConceptGraph, build_class8_curriculum_graph
from ai.competency_passport.competency_framework import COMPETENCY_DEFINITIONS

_STOPWORDS = {"the", "and", "of", "in", "to", "a", "an", "for", "with", "between", "on", "is", "are"}


def _tokenize(text: str) -> set[str]:
    return {w.strip(".,:;!?()[]{}\"'").lower() for w in text.split() if len(w.strip(".,:;!?()[]{}\"'")) > 2} - _STOPWORDS


def map_outcomes_to_resources(
    *,
    learning_outcomes: list[dict[str, Any]],
    lessons: list[dict[str, Any]] | None = None,
    activities: list[dict[str, Any]] | None = None,
    questions: list[dict[str, Any]] | None = None,
    projects: list[dict[str, Any]] | None = None,
    graph: ConceptGraph | None = None,
    min_match_score: float = 0.2,
) -> dict[str, Any]:
    """Map Curriculum -> Learning Outcomes -> Competencies -> Concepts -> Resources."""
    cg = graph or build_class8_curriculum_graph()
    comp_ids = set(COMPETENCY_DEFINITIONS.keys())

    mappings: list[dict[str, Any]] = []
    missing_mappings: list[str] = []
    unrelated_resources: list[dict[str, Any]] = []
    mapped_resource_ids: set[str] = set()

    for lo in learning_outcomes:
        lo_id = str(lo.get("outcome_id") or "")
        desc = str(lo.get("description") or "")
        lo_concepts = [c for c in (lo.get("concepts") or []) if c]
        # Discover concepts from ConceptGraph if not explicitly attached
        if not lo_concepts:
            for cname in cg.nodes:
                if cname.lower() in desc.lower():
                    lo_concepts.append(cname)

        lo_tokens = _tokenize(desc + " " + " ".join(lo_concepts))

        def _match_items(items: list[dict[str, Any]] | None, id_key: str, text_keys: tuple[str, ...]) -> list[dict[str, Any]]:
            matched: list[dict[str, Any]] = []
            for item in items or []:
                if not isinstance(item, dict):
                    continue
                iid = str(item.get(id_key) or item.get("id") or "")
                item_concepts = {str(c).lower() for c in (item.get("concepts") or [])}
                if item.get("topic"):
                    item_concepts.add(str(item["topic"]).lower())
                blob = " ".join(str(item.get(k) or "") for k in text_keys)
                item_tokens = _tokenize(blob)

                concept_overlap = len({c.lower() for c in lo_concepts} & item_concepts) > 0
                token_overlap = len(lo_tokens & item_tokens) / max(1, min(len(lo_tokens), len(item_tokens) or 1))
                score = 0.85 if concept_overlap else round(token_overlap, 2)

                if score >= min_match_score:
                    mapped_resource_ids.add(iid)
                    matched.append(
                        {
                            "resource_id": iid,
                            "title": item.get("title") or item.get("question") or iid,
                            "match_score": score,
                            "match_reason": "Exact concept match" if concept_overlap else f"Token overlap ({score})",
                            "uncertain_review_required": score < 0.5,
                            "source_ref": item.get("source_ref") or lo.get("source_ref"),
                        }
                    )
            return matched

        matched_lessons = _match_items(lessons, "id", ("title", "summary", "content", "topic"))
        matched_activities = _match_items(activities, "experiment_id", ("title", "description", "topic"))
        matched_questions = _match_items(questions, "id", ("question", "topic"))
        matched_projects = _match_items(projects, "project_id", ("title", "description", "topic"))

        if not (matched_lessons or matched_activities or matched_questions or matched_projects):
            missing_mappings.append(lo_id)

        # Map relevant competencies from existing COMPETENCY_DEFINITIONS
        linked_comps = ["conceptual_understanding"]
        if lo.get("practical_required") or matched_activities:
            linked_comps.append("scientific_inquiry")
        if matched_projects:
            linked_comps.append("practical_application")
        if matched_questions:
            linked_comps.append("analytical_problem_solving")
        linked_comps = [c for c in linked_comps if c in comp_ids]

        mappings.append(
            {
                "outcome_id": lo_id,
                "chapter": lo.get("chapter"),
                "description": desc,
                "concepts": lo_concepts,
                "competencies": linked_comps,
                "lessons": matched_lessons,
                "activities": matched_activities,
                "questions": matched_questions,
                "projects": matched_projects,
                "source_ref": lo.get("source_ref"),
                "page_ref": lo.get("page_ref"),
            }
        )

    # Identify unrelated resources that matched zero outcomes
    for pool, id_key in ((lessons, "id"), (activities, "experiment_id"), (questions, "id"), (projects, "project_id")):
        for item in pool or []:
            if not isinstance(item, dict):
                continue
            iid = str(item.get(id_key) or item.get("id") or "")
            if iid and iid not in mapped_resource_ids:
                unrelated_resources.append({"resource_id": iid, "reason": "No supporting learning outcome match found."})

    return {
        "mappings": mappings,
        "missing_mappings": missing_mappings,
        "unrelated_resources": unrelated_resources,
        "total_outcomes": len(learning_outcomes),
    }
