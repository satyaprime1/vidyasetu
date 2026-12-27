"""Feature 1 — AI Learning Strategy Simulator for VidyaSetu Round 10."""

from __future__ import annotations

from typing import Any

from ai.cognitive_engine.concept_graph import ConceptGraph, build_class8_curriculum_graph

_ACTION_DURATION_MINUTES: dict[str, int] = {
    "STUDY_NEW_CONCEPT": 25,
    "REEXPLAIN_CONCEPT": 20,
    "CORRECT_MISCONCEPTION": 15,
    "PRACTISE_WEAK_TOPIC": 20,
    "COMPLETE_ACTIVE_RECALL": 15,
    "REVISE_PREVIOUS_TOPIC": 15,
    "ATTEMPT_MOCK_EXAM": 35,
    "COMPLETE_VIRTUAL_EXPERIMENT": 20,
}


def _estimate_workload(activities: list[dict[str, Any]], available_minutes: int | None) -> dict[str, Any]:
    total_minutes = sum(int(a.get("estimated_minutes") or _ACTION_DURATION_MINUTES.get(a["action"], 20)) for a in activities)
    fits_schedule = None if available_minutes is None else total_minutes <= available_minutes
    return {
        "total_estimated_minutes": total_minutes,
        "available_study_minutes": available_minutes,
        "fits_available_schedule": fits_schedule,
        "schedule_conflict": False if fits_schedule is None else (not fits_schedule),
        "estimate_origin": "simulated_deterministic",
    }


def simulate_learning_strategies(
    *,
    goal_title: str,
    target_concepts: list[str],
    learner_state: dict[str, Any],
    graph: ConceptGraph | None = None,
    available_study_minutes: int | None = None,
    available_resources: list[str] | None = None,
    historical_outcomes: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Generate and compare alternative learning strategies before student selection."""
    if not target_concepts:
        raise ValueError("target_concepts must contain at least one concept.")

    cg = graph or build_class8_curriculum_graph()
    mastery = learner_state.get("topic_mastery", {})
    high_risk = set(learner_state.get("retention_estimates", {}).get("high_risk_topics", []))
    misconceptions = learner_state.get("identified_misconceptions", [])
    misc_topics = {m.get("topic") for m in misconceptions if isinstance(m, dict)}
    mastered_set = {
        t for t, info in mastery.items()
        if info.get("predicted", {}).get("longitudinal_state") == "mastered"
        or (info.get("observed", {}).get("accuracy_percent") or 0) >= 80.0
    }

    # Prerequisite sequence & missing prerequisites
    prereq_sequence: list[str] = []
    missing_prereqs: list[str] = []
    for tc in target_concepts:
        seq = cg.get_learning_sequence(tc) if tc in cg.nodes else [tc]
        for c in seq:
            if c not in prereq_sequence:
                prereq_sequence.append(c)
        if tc in cg.nodes:
            for mp in cg.find_missing_prerequisites(tc, mastered_set):
                if mp not in missing_prereqs:
                    missing_prereqs.append(mp)

    weak_gaps = [
        t for t in prereq_sequence
        if (mastery.get(t, {}).get("observed", {}).get("accuracy_percent") is not None
            and mastery[t]["observed"]["accuracy_percent"] < 60.0)
        or t in misc_topics
    ]

    # Historical outcome signal (never fabricates scores)
    hist_note = None
    if historical_outcomes:
        eff_count = sum(1 for o in historical_outcomes if str(o.get("classification", "")).upper() == "EFFECTIVE")
        hist_note = f"Informed by {len(historical_outcomes)} historical outcome(s) ({eff_count} effective)."

    def _make_plan(
        plan_id: str,
        name: str,
        focus: str,
        activities: list[dict[str, Any]],
        revision_freq: str,
        assessment_coverage: str,
        advantages: list[str],
        limitations: list[str],
        appropriateness: str,
    ) -> dict[str, Any]:
        workload = _estimate_workload(activities, available_study_minutes)
        covered = {a["concept"] for a in activities}
        coverage_pct = round((len(covered & set(prereq_sequence)) / max(1, len(prereq_sequence))) * 100.0, 1)
        return {
            "plan_id": plan_id,
            "strategy_name": name,
            "focus": focus,
            "activities": activities,
            "activity_count": len(activities),
            "workload": workload,
            "syllabus_coverage_percent": coverage_pct,
            "prerequisite_sequence": prereq_sequence,
            "missing_prerequisites": missing_prereqs,
            "revision_frequency": revision_freq,
            "existing_learning_gaps": weak_gaps,
            "expected_assessment_coverage": assessment_coverage,
            "available_resources_count": len(available_resources or []),
            "advantages": advantages,
            "limitations": limitations,
            "why_appropriate": appropriateness,
            "historical_evidence_note": hist_note,
            "estimate_origin": "simulated_deterministic",
            "score_prediction_fabricated": False,
        }

    # PLAN A — REVISION-FOCUSED
    plan_a_acts: list[dict[str, Any]] = []
    for c in prereq_sequence:
        if c in misc_topics:
            plan_a_acts.append({"action": "CORRECT_MISCONCEPTION", "concept": c, "estimated_minutes": 15})
        elif c in high_risk or c in weak_gaps or c not in mastered_set:
            plan_a_acts.append({"action": "REVISE_PREVIOUS_TOPIC", "concept": c, "estimated_minutes": 15})
            plan_a_acts.append({"action": "COMPLETE_ACTIVE_RECALL", "concept": c, "estimated_minutes": 15})
    if not plan_a_acts:
        plan_a_acts.append({"action": "COMPLETE_ACTIVE_RECALL", "concept": target_concepts[0], "estimated_minutes": 15})

    plan_a = _make_plan(
        "PLAN_A",
        "Revision-Focused",
        "Stabilize foundational concepts and active recall",
        plan_a_acts,
        revision_freq="high",
        assessment_coverage="Recall & concept checks",
        advantages=["Low cognitive overload", "Directly reduces forgetting risk on weak prerequisites"],
        limitations=["Fewer exam-style application questions", "No full mock exam included"],
        appropriateness="Best when forgetting risk or foundational gaps are high.",
    )

    # PLAN B — PRACTICE-FOCUSED
    plan_b_acts: list[dict[str, Any]] = []
    for c in target_concepts:
        plan_b_acts.append({"action": "PRACTISE_WEAK_TOPIC", "concept": c, "estimated_minutes": 20})
        plan_b_acts.append({"action": "COMPLETE_VIRTUAL_EXPERIMENT", "concept": c, "estimated_minutes": 20})
    plan_b_acts.append({"action": "ATTEMPT_MOCK_EXAM", "concept": target_concepts[0], "estimated_minutes": 35})

    plan_b = _make_plan(
        "PLAN_B",
        "Practice-Focused",
        "Application questions, targeted assessments, and error analysis",
        plan_b_acts,
        revision_freq="low",
        assessment_coverage="Application practice + Mock exam",
        advantages=["Builds problem-solving speed and exam confidence", "Includes mock exam practice"],
        limitations=["May skip prerequisite review if foundations are weak"],
        appropriateness="Best when core terminology is understood and application practice is needed.",
    )

    # PLAN C — BALANCED LEARNING
    plan_c_acts: list[dict[str, Any]] = []
    for mp in missing_prereqs[:2]:
        plan_c_acts.append({"action": "REEXPLAIN_CONCEPT", "concept": mp, "estimated_minutes": 20})
    for c in target_concepts:
        plan_c_acts.append({"action": "STUDY_NEW_CONCEPT", "concept": c, "estimated_minutes": 25})
        plan_c_acts.append({"action": "REVISE_PREVIOUS_TOPIC", "concept": c, "estimated_minutes": 15})
        plan_c_acts.append({"action": "PRACTISE_WEAK_TOPIC", "concept": c, "estimated_minutes": 20})
    plan_c_acts.append({"action": "ATTEMPT_MOCK_EXAM", "concept": target_concepts[0], "estimated_minutes": 35})

    plan_c = _make_plan(
        "PLAN_C",
        "Balanced Learning",
        "Concept study, spaced revision, practice, and mock exam",
        plan_c_acts,
        revision_freq="moderate",
        assessment_coverage="Comprehensive (concept + practice + mock exam)",
        advantages=["Balances conceptual clarity, retention, and exam readiness", "Addresses missing prerequisites"],
        limitations=["Highest total study time requirement"],
        appropriateness="Best for comprehensive chapter or exam preparation when study time allows.",
    )

    plans = [plan_a, plan_b, plan_c]
    return {
        "goal_title": goal_title,
        "target_concepts": list(target_concepts),
        "offline_mode": True,
        "gemini_called": False,
        "estimate_origin": "simulated_deterministic",
        "plans": plans,
        "recommended_default": (
            "PLAN_A"
            if (available_study_minutes is not None and plan_c["workload"]["total_estimated_minutes"] > available_study_minutes)
            else "PLAN_C"
        ),
        "student_selection_required": True,
    }


def select_preferred_strategy(simulation: dict[str, Any], selected_plan_id: str) -> dict[str, Any]:
    """Allow the student to inspect and select one of the simulated strategy plans."""
    for p in simulation.get("plans", []):
        if p.get("plan_id") == selected_plan_id:
            return {
                "selected": True,
                "plan_id": selected_plan_id,
                "strategy_name": p["strategy_name"],
                "plan": p,
            }
    raise ValueError(f"Unknown plan_id '{selected_plan_id}'.")
