"""Features D & F — Optimised Dynamic Learning Journey & Multi-Goal Planner."""

from __future__ import annotations

import uuid
from typing import Any

from ai.cognitive_engine.concept_graph import ConceptGraph, build_class8_curriculum_graph
from ai.orchestrator.module_router import IntelligentModuleRouter


def validate_journey_completion(journey: dict[str, Any]) -> dict[str, Any]:
    """Validate whether all required journey activities and reassessments are complete."""
    activities = journey.get("activities", [])
    total = len(activities)
    completed = sum(1 for a in activities if a.get("status") == "completed")
    pending_reassessments = [
        a for a in activities if a.get("reassessment_required") and a.get("status") != "completed"
    ]
    is_complete = total > 0 and completed == total and not pending_reassessments
    return {
        "journey_id": journey.get("journey_id"),
        "is_complete": is_complete,
        "completed_steps": completed,
        "total_steps": total,
        "pending_reassessments": len(pending_reassessments),
        "journey_status": "completed" if is_complete else str(journey.get("journey_status") or "active"),
    }


def build_personal_learning_journey(
    *,
    objective: str,
    target_concept: str,
    learner_state: dict[str, Any],
    student_goal: dict[str, Any] | None = None,
    graph: ConceptGraph | None = None,
    router: IntelligentModuleRouter | None = None,
    journey_id: str | None = None,
    offline_mode: bool = True,
) -> dict[str, Any]:
    """Build an adaptive, duplicate-free, prerequisite-ordered learning journey."""
    cg = graph or build_class8_curriculum_graph()
    mod_router = router or IntelligentModuleRouter(graph=cg)

    required_concepts = (
        cg.get_learning_sequence(target_concept)
        if target_concept in cg.nodes
        else [target_concept]
    )
    mastery = learner_state.get("topic_mastery", {})
    misconceptions = learner_state.get("identified_misconceptions", [])
    misc_topics = {m.get("topic") for m in misconceptions if isinstance(m, dict)}
    high_risk = set(learner_state.get("retention_estimates", {}).get("high_risk_topics", []))

    activities: list[dict[str, Any]] = []
    seen_pairs: set[tuple[str, str]] = set()
    step_num = 1

    def _add_step(action: str, concept: str, expected_outcome: str, criteria: str, reassess: bool) -> None:
        nonlocal step_num
        if (action, concept) in seen_pairs:
            return  # Duplicate activity prevention
        seen_pairs.add((action, concept))
        sel = mod_router.select_module(
            action,
            context={"topic": concept, "lesson_content": objective},
            preferred_format=learner_state.get("preferences", {}).get("preferred_format"),
            offline_mode=offline_mode,
        )
        activities.append(
            {
                "step_number": step_num,
                "action": action,
                "concept": concept,
                "selected_module": sel["selected_module"],
                "why_selected": sel["why_selected"],
                "expected_outcome": expected_outcome,
                "completion_criteria": criteria,
                "reassessment_required": reassess,
                "status": "pending",
            }
        )
        step_num += 1

    target_info = mastery.get(target_concept, {})
    has_target_evidence = target_info.get("observed", {}).get("attempt_count", 0) > 0
    if not has_target_evidence:
        _add_step(
            "COMPLETE_ACTIVE_RECALL",
            target_concept,
            f"Establish baseline understanding of {target_concept}.",
            "Complete 3 diagnostic recall questions.",
            reassess=False,
        )

    for prereq in required_concepts[:-1]:
        p_info = mastery.get(prereq, {})
        p_acc = p_info.get("observed", {}).get("accuracy_percent")
        p_state = p_info.get("predicted", {}).get("longitudinal_state")
        is_solid = (p_state == "mastered" or (p_acc is not None and p_acc >= 80.0)) and prereq not in high_risk
        if is_solid:
            continue
        if prereq in misc_topics:
            _add_step(
                "CORRECT_MISCONCEPTION",
                prereq,
                f"Resolve misconception in prerequisite '{prereq}'.",
                "Pass follow-up verification question.",
                reassess=True,
            )
        else:
            _add_step(
                "REVISE_PREVIOUS_TOPIC" if p_acc is not None else "STUDY_NEW_CONCEPT",
                prereq,
                f"Strengthen foundational prerequisite '{prereq}'.",
                "Achieve >= 70% on prerequisite check.",
                reassess=False,
            )

    t_acc = target_info.get("observed", {}).get("accuracy_percent")
    if target_concept in misc_topics:
        _add_step(
            "CORRECT_MISCONCEPTION",
            target_concept,
            f"Correct identified misconception in '{target_concept}'.",
            "Explain correct rule without error.",
            reassess=True,
        )
    elif t_acc is not None and t_acc < 60.0:
        _add_step(
            "REEXPLAIN_CONCEPT",
            target_concept,
            f"Rebuild conceptual clarity on '{target_concept}' via step-by-step explanation.",
            "Complete guided explanation check.",
            reassess=False,
        )
        _add_step(
            "PRACTISE_WEAK_TOPIC",
            target_concept,
            f"Improve problem-solving accuracy on '{target_concept}'.",
            "Score >= 70% on 5 practice questions.",
            reassess=True,
        )
    else:
        _add_step(
            "STUDY_NEW_CONCEPT",
            target_concept,
            f"Learn core principles of '{target_concept}'.",
            "Complete lesson summary and checkpoint.",
            reassess=False,
        )

    if target_concept in cg.nodes and cg.nodes[target_concept].subject in {"Science", "Mathematics"}:
        _add_step(
            "COMPLETE_VIRTUAL_EXPERIMENT",
            target_concept,
            f"Apply '{target_concept}' in an interactive simulation.",
            "Complete simulation prediction and observation.",
            reassess=False,
        )

    _add_step(
        "COMPLETE_ACTIVE_RECALL",
        target_concept,
        f"Verify retention and mastery of '{target_concept}'.",
        "Score >= 80% on reassessment.",
        reassess=True,
    )

    return {
        "journey_id": journey_id or f"journey-{uuid.uuid4().hex[:8]}",
        "student_goal": student_goal or {"title": objective, "topic": target_concept},
        "learning_objective": objective,
        "target_concept": target_concept,
        "required_concepts": required_concepts,
        "required_prerequisites": required_concepts[:-1],
        "journey_status": "active",
        "starting_knowledge_state": {
            "completed_lessons": learner_state.get("completed_lessons", []),
            "target_mastery": target_info,
            "active_misconceptions": [m.get("id") for m in misconceptions if isinstance(m, dict)],
        },
        "activities": activities,
        "adaptation_rules": {
            "skip_revision_when_mastered": True,
            "insert_reexplanation_when_score_below": 60,
        },
        "student_editable": True,
        "goals_modified_without_consent": False,
    }


def adapt_learning_journey(
    journey: dict[str, Any],
    *,
    latest_score_percent: float,
    struggling: bool = False,
) -> dict[str, Any]:
    """Adapt an existing learning journey and explain significant plan changes."""
    activities = list(journey.get("activities", []))
    target = journey.get("target_concept", "Concept")
    explanation = "No plan change required."

    if struggling or latest_score_percent < 60.0:
        insertion = {
            "step_number": len(activities) + 1,
            "action": "REEXPLAIN_CONCEPT",
            "concept": target,
            "selected_module": "tutor_misconception",
            "why_selected": f"Student scored {latest_score_percent}% (< 60%); adapted plan with simpler re-explanation.",
            "expected_outcome": f"Address struggle on '{target}' before moving forward.",
            "completion_criteria": "Complete simplified walkthrough.",
            "reassessment_required": True,
            "status": "pending",
        }
        activities.insert(max(0, len(activities) - 1), insertion)
        explanation = (
            f"Added a targeted re-explanation of '{target}' because recent performance was "
            f"{latest_score_percent}% (< 60%)."
        )
    elif latest_score_percent >= 85.0:
        before_len = len(activities)
        activities = [
            act for act in activities
            if not (act.get("status") == "pending" and act.get("action") == "REVISE_PREVIOUS_TOPIC")
        ]
        if len(activities) < before_len:
            explanation = (
                f"Removed {before_len - len(activities)} redundant revision step(s) because "
                f"recent performance reached {latest_score_percent}% (>= 85%)."
            )

    for idx, act in enumerate(activities, start=1):
        act["step_number"] = idx

    updated = dict(journey)
    updated["activities"] = activities
    updated["adapted_for_score_percent"] = latest_score_percent
    updated["adaptation_explanation"] = explanation
    return updated


def plan_multi_goal_journey(
    goals: list[dict[str, Any]],
    learner_state: dict[str, Any],
    *,
    graph: ConceptGraph | None = None,
    available_resources: list[str] | None = None,
    daily_study_minutes: int | None = None,
) -> dict[str, Any]:
    """Prioritize multiple student goals with prerequisite scheduling, conflict detection, and workload awareness."""
    if not goals:
        return {
            "status": "no_goals",
            "prioritized_goals": [],
            "goal_conflicts": [],
            "workload_summary": None,
            "student_controllable": True,
            "irreversible_actions_taken": False,
        }

    cg = graph or build_class8_curriculum_graph()
    mastery = learner_state.get("topic_mastery", {})
    high_risk = set(learner_state.get("retention_estimates", {}).get("high_risk_topics", []))
    resources = set(r.lower() for r in (available_resources or []))
    mastered_set = {
        t for t, info in mastery.items()
        if (info.get("observed", {}).get("accuracy_percent") or 0) >= 80.0
    }

    scored_goals: list[dict[str, Any]] = []
    seen_topics: dict[str, str] = {}
    goal_conflicts: list[dict[str, Any]] = []

    for idx, g in enumerate(goals):
        if not isinstance(g, dict):
            continue
        gid = str(g.get("goal_id") or f"goal-{idx + 1}")
        title = str(g.get("title") or g.get("topic") or f"Goal {idx + 1}")
        topic = str(g.get("topic") or "").strip()
        goal_type = str(g.get("type") or "concept").lower()
        importance = float(g.get("importance", 3))

        if topic:
            if topic in seen_topics:
                goal_conflicts.append(
                    {
                        "goal_ids": [seen_topics[topic], gid],
                        "topic": topic,
                        "issue": f"Duplicate or overlapping focus on '{topic}'.",
                    }
                )
            seen_topics[topic] = gid

        gap_bonus = 0.0
        retention_bonus = 0.0
        prereq_penalty = 0.0
        missing_prereqs: list[str] = []
        effort_minutes = g.get("estimated_minutes")

        if topic and topic in mastery:
            acc = mastery[topic].get("observed", {}).get("accuracy_percent")
            if acc is not None and acc < 60.0:
                gap_bonus = 20.0
        if topic and topic in high_risk:
            retention_bonus = 15.0
        if topic and topic in cg.nodes:
            missing_prereqs = cg.find_missing_prerequisites(topic, mastered_set)
            if missing_prereqs:
                prereq_penalty = 10.0

        req_res = {str(r).lower() for r in (g.get("required_resources") or [])}
        resource_available = True if not req_res or not resources else req_res.issubset(resources)
        res_penalty = 0.0 if resource_available else 25.0

        priority_score = round(importance * 15.0 + gap_bonus + retention_bonus - prereq_penalty - res_penalty, 2)
        goal_completed = bool(topic and topic in mastered_set and not missing_prereqs)

        scored_goals.append(
            {
                "goal_id": gid,
                "title": title,
                "topic": topic or None,
                "type": goal_type,
                "student_importance": importance,
                "priority_score": priority_score,
                "missing_prerequisites": missing_prereqs,
                "estimated_minutes": effort_minutes if isinstance(effort_minutes, (int, float)) else None,
                "resource_available": resource_available,
                "goal_completed": goal_completed,
                "rationale": (
                    f"Importance={importance}, gap_bonus={gap_bonus}, "
                    f"retention_bonus={retention_bonus}, prereq_penalty={prereq_penalty}."
                ),
                "locked": False,
            }
        )

    scored_goals.sort(key=lambda x: (-x["priority_score"], x["title"]))

    # Workload-aware check ONLY when daily_study_minutes is explicitly provided
    workload_summary = None
    if isinstance(daily_study_minutes, int) and daily_study_minutes > 0:
        scheduled: list[str] = []
        deferred: list[str] = []
        used = 0
        for g in scored_goals:
            est = g["estimated_minutes"] or 20
            if used + est <= daily_study_minutes or not scheduled:
                scheduled.append(g["goal_id"])
                used += est
            else:
                deferred.append(g["goal_id"])
        workload_summary = {
            "daily_study_minutes": daily_study_minutes,
            "scheduled_today": scheduled,
            "deferred_for_later": deferred,
            "estimated_total_minutes": used,
        }

    completed_count = sum(1 for g in scored_goals if g["goal_completed"])
    return {
        "status": "planned",
        "prioritized_goals": scored_goals,
        "goal_conflicts": goal_conflicts,
        "workload_summary": workload_summary,
        "goal_completion_analysis": {
            "completed_goals": completed_count,
            "total_goals": len(scored_goals),
        },
        "student_controllable": True,
        "irreversible_actions_taken": False,
    }
