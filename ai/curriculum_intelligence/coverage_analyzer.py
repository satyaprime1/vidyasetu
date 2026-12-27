"""Phase 5 — Curriculum Coverage Gap Analyser."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ai.cognitive_engine.concept_graph import ConceptGraph, build_class8_curriculum_graph

COVERAGE_STATUSES = (
    "FULLY_COVERED",
    "PARTIALLY_COVERED",
    "NOT_COVERED",
    "MISALIGNED",
    "DUPLICATED",
    "INSUFFICIENT_EVIDENCE",
)


@dataclass(frozen=True)
class CoverageRules:
    """Configurable rules for classifying curriculum outcome coverage."""

    min_lessons_per_outcome: int = 1
    min_questions_per_outcome: int = 1
    max_lessons_before_duplicated: int = 3


def analyze_curriculum_coverage_gaps(
    *,
    learning_outcomes: list[dict[str, Any]],
    outcome_mappings: list[dict[str, Any]],
    graph: ConceptGraph | None = None,
    rules: CoverageRules | None = None,
) -> dict[str, Any]:
    """Classify each learning outcome's resource coverage without arbitrary percentages."""
    cfg = rules or CoverageRules()
    cg = graph or build_class8_curriculum_graph()
    map_by_id = {m["outcome_id"]: m for m in outcome_mappings}

    outcome_reports: list[dict[str, Any]] = []
    covered_concepts: set[str] = set()
    for m in outcome_mappings:
        if m.get("lessons"):
            covered_concepts.update(m.get("concepts") or [])

    for lo in learning_outcomes:
        lo_id = str(lo.get("outcome_id") or "")
        mapping = map_by_id.get(lo_id)
        if not mapping:
            outcome_reports.append(
                {
                    "outcome_id": lo_id,
                    "status": "INSUFFICIENT_EVIDENCE",
                    "gaps": ["No mapping data available for this outcome."],
                }
            )
            continue

        lessons = mapping.get("lessons", [])
        questions = mapping.get("questions", [])
        activities = mapping.get("activities", [])
        projects = mapping.get("projects", [])
        practical_req = bool(lo.get("practical_required"))

        gaps: list[str] = []
        if len(lessons) < cfg.min_lessons_per_outcome:
            gaps.append("Outcome has no supporting lesson.")
        if len(questions) < cfg.min_questions_per_outcome:
            gaps.append("Lesson/outcome has no corresponding assessment questions.")
        if practical_req and not (activities or projects):
            gaps.append("Practical outcome lacks virtual lab activity or project.")

        # Check missing prerequisite coverage in ConceptGraph
        missing_prereqs: list[str] = []
        for c in mapping.get("concepts") or []:
            if c in cg.nodes:
                for pre in cg.get_prerequisites(c):
                    if pre not in covered_concepts:
                        missing_prereqs.append(pre)
        if missing_prereqs:
            gaps.append(f"Missing prerequisite lesson coverage: {', '.join(sorted(set(missing_prereqs)))}.")

        # Classify strictly by documented rules
        if not lessons and not questions and not activities and not projects:
            status = "NOT_COVERED"
        elif len(lessons) >= cfg.max_lessons_before_duplicated:
            status = "DUPLICATED"
            gaps.append(f"Overrepresented/duplicated lessons ({len(lessons)} lessons mapped).")
        elif all(l.get("uncertain_review_required") for l in lessons) and lessons:
            status = "MISALIGNED"
            gaps.append("Mapped lessons have weak/uncertain alignment to outcome.")
        elif gaps:
            status = "PARTIALLY_COVERED"
        else:
            status = "FULLY_COVERED"

        outcome_reports.append(
            {
                "outcome_id": lo_id,
                "chapter": lo.get("chapter"),
                "description": lo.get("description"),
                "status": status,
                "gaps": gaps,
                "counts": {
                    "lessons": len(lessons),
                    "questions": len(questions),
                    "activities": len(activities),
                    "projects": len(projects),
                },
            }
        )

    summary = {st: sum(1 for r in outcome_reports if r["status"] == st) for st in COVERAGE_STATUSES}
    return {
        "outcome_reports": outcome_reports,
        "status_summary": summary,
        "total_outcomes": len(outcome_reports),
    }
