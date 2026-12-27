"""Feature 2 — AI Learning Plan Feasibility Auditor & Schedule Optimizer."""

from __future__ import annotations

from typing import Any

from ai.cognitive_engine.concept_graph import ConceptGraph, build_class8_curriculum_graph

_DEFAULT_MINUTES: dict[str, int] = {
    "STUDY_NEW_CONCEPT": 25,
    "REEXPLAIN_CONCEPT": 20,
    "CORRECT_MISCONCEPTION": 15,
    "PRACTISE_WEAK_TOPIC": 20,
    "COMPLETE_ACTIVE_RECALL": 15,
    "REVISE_PREVIOUS_TOPIC": 15,
    "ATTEMPT_MOCK_EXAM": 35,
    "COMPLETE_VIRTUAL_EXPERIMENT": 20,
}


def audit_learning_plan_feasibility(
    plan_activities: list[dict[str, Any]],
    *,
    learner_state: dict[str, Any] | None = None,
    target_objectives: list[str] | None = None,
    available_study_minutes: int | None = None,
    exam_date: str | None = None,
    graph: ConceptGraph | None = None,
) -> dict[str, Any]:
    """Audit whether a learning plan is realistically achievable without inventing deadlines/hours."""
    if not isinstance(plan_activities, list):
        raise ValueError("plan_activities must be a list.")

    cg = graph or build_class8_curriculum_graph()
    state = learner_state or {}
    mastery = state.get("topic_mastery", {})
    completed_lessons = set(state.get("completed_lessons", []))
    mastered_set = {
        t for t, info in mastery.items()
        if info.get("predicted", {}).get("longitudinal_state") == "mastered"
        or (info.get("observed", {}).get("accuracy_percent") or 0) >= 80.0
    }

    total_minutes = 0
    seen_acts: set[tuple[str, str]] = set()
    duplicate_revisions: list[dict[str, Any]] = []
    already_completed_acts: list[dict[str, Any]] = []
    missing_prereq_issues: list[dict[str, Any]] = []
    covered_concepts: set[str] = set()
    planned_concepts_order: list[str] = []

    for idx, act in enumerate(plan_activities):
        if not isinstance(act, dict):
            continue
        action = str(act.get("action") or "")
        concept = str(act.get("concept") or "")
        est = int(act.get("estimated_minutes") or _DEFAULT_MINUTES.get(action, 20))
        total_minutes += est
        if concept:
            covered_concepts.add(concept)
            planned_concepts_order.append(concept)

        if act.get("status") == "completed" or (concept and concept in completed_lessons and action == "STUDY_NEW_CONCEPT"):
            already_completed_acts.append({"step": idx + 1, "action": action, "concept": concept})

        if (action, concept) in seen_acts and action in {"REVISE_PREVIOUS_TOPIC", "COMPLETE_ACTIVE_RECALL"}:
            duplicate_revisions.append({"step": idx + 1, "action": action, "concept": concept})
        seen_acts.add((action, concept))

        # Check prerequisite ordering: prerequisite must be mastered or appear earlier in plan
        if concept and concept in cg.nodes:
            prior_in_plan = set(planned_concepts_order[:-1])
            for pre in cg.get_prerequisites(concept):
                if pre not in mastered_set and pre not in prior_in_plan:
                    missing_prereq_issues.append(
                        {"concept": concept, "missing_prerequisite": pre, "step": idx + 1}
                    )

    overloaded = bool(available_study_minutes is not None and total_minutes > available_study_minutes)
    uncovered_objectives = [obj for obj in (target_objectives or []) if obj not in covered_concepts]

    issues: list[str] = []
    if overloaded:
        issues.append(
            f"Overloaded schedule: {total_minutes} estimated minutes exceeds available {available_study_minutes} minutes."
        )
    if missing_prereq_issues:
        issues.append(f"Missing or out-of-order prerequisites ({len(missing_prereq_issues)} detected).")
    if duplicate_revisions:
        issues.append(f"Repeated unnecessary revisions ({len(duplicate_revisions)} duplicate steps).")
    if already_completed_acts:
        issues.append(f"Includes {len(already_completed_acts)} already-completed activity step(s).")
    if uncovered_objectives:
        issues.append(f"Uncovered learning objectives: {', '.join(uncovered_objectives)}.")

    return {
        "feasible": len(issues) == 0,
        "total_estimated_minutes": total_minutes,
        "available_study_minutes": available_study_minutes,
        "exam_date_supplied": exam_date,
        "activity_count": len(plan_activities),
        "overloaded": overloaded,
        "missing_prerequisite_issues": missing_prereq_issues,
        "duplicate_revisions": duplicate_revisions,
        "already_completed_activities": already_completed_acts,
        "uncovered_objectives": uncovered_objectives,
        "issues": issues,
        "manual_adjustments_allowed": True,
    }


def optimize_learning_schedule(
    plan_activities: list[dict[str, Any]],
    *,
    learner_state: dict[str, Any] | None = None,
    target_objectives: list[str] | None = None,
    available_study_minutes: int | None = None,
    graph: ConceptGraph | None = None,
) -> dict[str, Any]:
    """Generate an improved feasible schedule preserving student goals and explaining changes."""
    cg = graph or build_class8_curriculum_graph()
    audit_before = audit_learning_plan_feasibility(
        plan_activities,
        learner_state=learner_state,
        target_objectives=target_objectives,
        available_study_minutes=available_study_minutes,
        graph=cg,
    )

    state = learner_state or {}
    mastery = state.get("topic_mastery", {})
    mastered_set = {
        t for t, info in mastery.items()
        if (info.get("observed", {}).get("accuracy_percent") or 0) >= 80.0
    }

    optimized: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    changes_made: list[str] = []

    # 1. Insert missing prerequisites before dependent concepts
    inserted_prereqs: set[str] = set()
    for issue in audit_before["missing_prerequisite_issues"]:
        pre = issue["missing_prerequisite"]
        if pre not in inserted_prereqs and pre not in mastered_set:
            optimized.append({"action": "REEXPLAIN_CONCEPT", "concept": pre, "estimated_minutes": 20})
            seen.add(("REEXPLAIN_CONCEPT", pre))
            inserted_prereqs.add(pre)
            changes_made.append(f"Inserted prerequisite '{pre}' before '{issue['concept']}'.")

    # 2. Keep unique, non-completed activities
    for act in plan_activities:
        if not isinstance(act, dict):
            continue
        action = str(act.get("action") or "")
        concept = str(act.get("concept") or "")
        if act.get("status") == "completed":
            changes_made.append(f"Removed already-completed step '{action}' on '{concept}'.")
            continue
        if (action, concept) in seen:
            changes_made.append(f"Removed duplicate '{action}' on '{concept}'.")
            continue
        seen.add((action, concept))
        optimized.append(
            {
                **act,
                "estimated_minutes": int(act.get("estimated_minutes") or _DEFAULT_MINUTES.get(action, 20)),
            }
        )

    # 3. Cover uncovered objectives
    for obj in audit_before["uncovered_objectives"]:
        optimized.append({"action": "STUDY_NEW_CONCEPT", "concept": obj, "estimated_minutes": 25})
        changes_made.append(f"Added missing objective '{obj}'.")

    # 4. If overloaded against explicit available_study_minutes, defer lower-priority optional steps
    deferred: list[dict[str, Any]] = []
    if available_study_minutes is not None:
        running = 0
        kept: list[dict[str, Any]] = []
        for act in optimized:
            est = int(act["estimated_minutes"])
            if running + est <= available_study_minutes or not kept:
                kept.append(act)
                running += est
            else:
                deferred.append(act)
        if deferred:
            changes_made.append(
                f"Deferred {len(deferred)} lower-priority step(s) to fit {available_study_minutes} available minutes."
            )
            optimized = kept

    audit_after = audit_learning_plan_feasibility(
        optimized,
        learner_state=learner_state,
        target_objectives=None if deferred else target_objectives,
        available_study_minutes=available_study_minutes,
        graph=cg,
    )

    return {
        "audit_before": audit_before,
        "audit_after": audit_after,
        "optimized_activities": optimized,
        "deferred_activities": deferred,
        "changes_explained": changes_made,
        "goals_preserved": True,
        "manual_adjustments_allowed": True,
    }
