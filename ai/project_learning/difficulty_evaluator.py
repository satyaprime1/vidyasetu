"""Project difficulty & prerequisite evaluator using ConceptGraph."""

from __future__ import annotations

from typing import Any

from ai.cognitive_engine.concept_graph import ConceptGraph, build_class8_curriculum_graph

_LEVEL_RANK = {"Beginner": 1, "Intermediate": 2, "Advanced": 3}


def evaluate_project_difficulty(
    project: dict[str, Any],
    *,
    student_level: str = "Beginner",
    mastered_concepts: list[str] | None = None,
    adult_supervision: bool = False,
    graph: ConceptGraph | None = None,
) -> dict[str, Any]:
    """Classify project suitability based on level, prerequisites, and supervision."""
    active_graph = graph or build_class8_curriculum_graph()
    proj_diff = str(project.get("difficulty") or "Beginner").title()
    s_rank = _LEVEL_RANK.get(student_level.title(), 1)
    p_rank = _LEVEL_RANK.get(proj_diff, 1)

    mastered_set = {m.strip().lower() for m in (mastered_concepts or []) if m}
    missing_prereqs: list[str] = []
    if mastered_concepts is not None:
        for concept in project.get("concepts", project.get("concept_background", [])):
            if concept in active_graph.nodes:
                for prereq in active_graph.get_prerequisites(concept):
                    if prereq.lower() not in mastered_set and prereq not in missing_prereqs:
                        missing_prereqs.append(prereq)

    if p_rank - s_rank >= 2 or (p_rank > s_rank and len(missing_prereqs) >= 2):
        status = "Not suitable"
        reason = (
            f"Project difficulty ({proj_diff}) exceeds {student_level} level "
            f"and requires missing prerequisites: {', '.join(missing_prereqs) or 'none'}."
        )
    elif p_rank > s_rank:
        status = "Requires simplification"
        reason = f"Project ({proj_diff}) is above {student_level} level; simplify steps or build foundational version first."
    elif missing_prereqs or (proj_diff != "Beginner" and not adult_supervision):
        status = "Suitable with guidance"
        reason = (
            f"Suitable with teacher/adult guidance"
            + (f" (review prerequisites: {', '.join(missing_prereqs)})." if missing_prereqs else ".")
        )
    else:
        status = "Suitable"
        reason = f"Matches {student_level} level with all prerequisites satisfied."

    return {
        "difficulty_status": status,
        "project_difficulty": proj_diff,
        "student_level": student_level,
        "missing_prerequisites": missing_prereqs,
        "reason": reason,
    }
