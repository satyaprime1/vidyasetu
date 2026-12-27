"""Feature B — Next-Best-Learning-Action Engine for VidyaSetu Round 10."""

from __future__ import annotations

from typing import Any

from ai.cognitive_engine.concept_graph import ConceptGraph, build_class8_curriculum_graph

NEXT_BEST_ACTIONS: tuple[str, ...] = (
    "STUDY_NEW_CONCEPT",
    "REEXPLAIN_CONCEPT",
    "CORRECT_MISCONCEPTION",
    "PRACTISE_WEAK_TOPIC",
    "COMPLETE_ACTIVE_RECALL",
    "REVISE_PREVIOUS_TOPIC",
    "ATTEMPT_MOCK_EXAM",
    "COMPLETE_VIRTUAL_EXPERIMENT",
    "CONTINUE_PROJECT",
    "COMPLETE_ORAL_ASSESSMENT",
    "EXPLORE_ADVANCED_CONCEPT",
)


def _effectiveness_penalty(
    action: str,
    topic: str | None,
    previous_outcomes: list[dict[str, Any]] | None,
) -> float:
    """Penalize actions that were recently tried on the same topic and marked ineffective."""
    if not previous_outcomes:
        return 0.0
    penalty = 0.0
    for outcome in previous_outcomes:
        if not isinstance(outcome, dict):
            continue
        if outcome.get("action") == action and (not topic or outcome.get("topic") == topic):
            if outcome.get("classification") == "ineffective":
                penalty += 25.0
    return penalty


def score_candidate_actions(
    learner_state: dict[str, Any],
    *,
    graph: ConceptGraph | None = None,
    available_lessons: list[dict[str, Any]] | None = None,
    previous_intervention_outcomes: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Score all relevant candidate learning actions using transparent deterministic rules."""
    cg = graph or build_class8_curriculum_graph()
    mastery = learner_state.get("topic_mastery", {})
    misconceptions = learner_state.get("identified_misconceptions", [])
    retention = learner_state.get("retention_estimates", {})
    exam_readiness = learner_state.get("exam_readiness", {})
    project_progress = learner_state.get("project_progress", {})
    preferences = learner_state.get("preferences", {})
    goals = learner_state.get("goals", [])
    completed_lessons = set(learner_state.get("completed_lessons", []))

    high_risk_topics = list(retention.get("high_risk_topics", []))
    readiness_report = exam_readiness.get("readiness_report", {})
    readiness_status = str(readiness_report.get("readiness_status") or "")
    competency_profiles = learner_state.get("demonstrated_competencies", {}).get("competency_profiles", [])

    goal_topics = {str(g.get("topic") or g.get("target") or "").strip() for g in goals if isinstance(g, dict)}
    goal_types = {str(g.get("type") or "").lower() for g in goals if isinstance(g, dict)}
    preferred_mode = str(preferences.get("preferred_format") or "").lower()

    candidates: list[dict[str, Any]] = []

    def _add(action: str, topic: str | None, base_score: float, reasons: list[str], evidence: list[str]) -> None:
        score = base_score
        if topic and topic in goal_topics:
            score += 10.0
            reasons.append(f"Aligns with student goal '{topic}'.")
        penalty = _effectiveness_penalty(action, topic, previous_intervention_outcomes)
        if penalty > 0:
            score -= penalty
            reasons.append("Adjusted down because prior similar intervention was ineffective.")
        candidates.append(
            {
                "action": action,
                "topic": topic,
                "score": round(max(0.0, score), 2),
                "reasons": reasons,
                "supporting_evidence": evidence,
            }
        )

    # 1. Misconception correction (highest pedagogical priority when detected)
    if misconceptions:
        first_misc = misconceptions[0]
        m_topic = first_misc.get("topic") or "Current Concept"
        _add(
            "CORRECT_MISCONCEPTION",
            m_topic,
            92.0,
            [f"Active misconception detected in '{m_topic}'."],
            [f"misconception:{first_misc.get('id', 'detected')}"],
        )

    # 2. High forgetting risk -> Active Recall or Revision
    if high_risk_topics:
        top_risk = high_risk_topics[0]
        _add(
            "COMPLETE_ACTIVE_RECALL",
            top_risk,
            82.0,
            [f"High forgetting risk predicted for '{top_risk}'."],
            [f"forgetting_risk:high:{top_risk}"],
        )
        _add(
            "REVISE_PREVIOUS_TOPIC",
            top_risk,
            76.0,
            [f"Spaced revision needed to stabilize retention for '{top_risk}'."],
            [f"retention_schedule:{top_risk}"],
        )

    # 3. Weak topics & prerequisites
    mastered_set = {
        t for t, info in mastery.items()
        if info.get("predicted", {}).get("longitudinal_state") == "mastered"
        or (info.get("observed", {}).get("accuracy_percent") or 0) >= 80.0
    }
    weak_topics = [
        (t, info)
        for t, info in mastery.items()
        if (info.get("observed", {}).get("accuracy_percent") is not None and info["observed"]["accuracy_percent"] < 60.0)
        or info.get("predicted", {}).get("longitudinal_state") in {"needs_revision", "weak"}
    ]
    for topic, info in weak_topics[:3]:
        acc = info["observed"]["accuracy_percent"]
        missing_prereqs = cg.find_missing_prerequisites(topic, mastered_set) if topic in cg.nodes else []
        if missing_prereqs:
            prereq = missing_prereqs[0]
            _add(
                "REEXPLAIN_CONCEPT",
                prereq,
                84.0,
                [f"Prerequisite '{prereq}' is not yet mastered before '{topic}'."],
                [f"prerequisite_gap:{prereq}->{topic}"],
            )
        else:
            _add(
                "PRACTISE_WEAK_TOPIC",
                topic,
                78.0,
                [f"Observed accuracy in '{topic}' is {acc}% (< 60%)."],
                [f"quiz_accuracy:{topic}={acc}%"],
            )
            if preferred_mode in {"visual", "audio", "multimodal"}:
                _add(
                    "REEXPLAIN_CONCEPT",
                    topic,
                    80.0,
                    [f"Alternative {preferred_mode} explanation matches student preference for weak topic '{topic}'."],
                    [f"preference:{preferred_mode}", f"quiz_accuracy:{topic}={acc}%"],
                )

    # 4. Exam readiness / Mock exam
    if "exam" in goal_types or readiness_status in {"partially_ready", "ready", "needs_practice"}:
        exam_score = 74.0 if "exam" in goal_types else 64.0
        if readiness_status == "not_ready":
            exam_score -= 15.0  # Prefer foundational revision before mock exam
        _add(
            "ATTEMPT_MOCK_EXAM",
            next(iter(goal_topics), None),
            exam_score,
            [f"Exam readiness status is '{readiness_status or 'pending'}'."],
            [f"readiness_status:{readiness_status or 'unknown'}"],
        )

    # 5. Virtual experiment (for Science/Physics/Math concepts or hands-on preference)
    if preferred_mode in {"interactive", "lab", "simulation"} or any(
        t in cg.nodes and cg.nodes[t].subject == "Science" for t in (goal_topics or mastery.keys())
    ):
        lab_topic = next((t for t in goal_topics if t in cg.nodes), "Electric Current")
        lab_score = 72.0 if preferred_mode in {"interactive", "lab", "simulation"} else 58.0
        _add(
            "COMPLETE_VIRTUAL_EXPERIMENT",
            lab_topic,
            lab_score,
            [f"Hands-on simulation reinforces conceptual understanding of '{lab_topic}'."],
            [f"virtual_lab_available:{lab_topic}"],
        )

    # 6. Project continuation
    if project_progress.get("active_milestones") or "project" in goal_types:
        _add(
            "CONTINUE_PROJECT",
            next(iter(goal_topics), None),
            73.0 if project_progress.get("active_milestones") else 62.0,
            ["Active project milestones or project learning goal present."],
            [f"active_milestones:{len(project_progress.get('active_milestones', []))}"],
        )

    # 7. Oral assessment for competency verification
    insufficient_comp = [
        c for c in competency_profiles if c.get("proficiency") in {"insufficient_evidence", "emerging"}
    ]
    if insufficient_comp or "oral" in preferred_mode:
        _add(
            "COMPLETE_ORAL_ASSESSMENT",
            next(iter(goal_topics), None),
            60.0 if "oral" not in preferred_mode else 72.0,
            ["Oral viva / teach-back provides direct competency evidence."],
            [f"competency_gaps:{len(insufficient_comp)}"],
        )

    # 8. Study new concept (from available lessons or graph) or Explore advanced
    unstudied_lesson_topic = None
    for lesson in available_lessons or []:
        if isinstance(lesson, dict) and lesson.get("id") and lesson["id"] not in completed_lessons:
            unstudied_lesson_topic = str(lesson.get("title") or lesson["id"])
            break
    if unstudied_lesson_topic or not mastery:
        target = unstudied_lesson_topic or next(iter(goal_topics), "Electric Charge")
        _add(
            "STUDY_NEW_CONCEPT",
            target,
            70.0 if not mastery else 65.0,
            [f"New concept '{target}' is ready to study."],
            ["available_lesson_content" if unstudied_lesson_topic else "initial_curriculum_start"],
        )

    if mastered_set and not weak_topics and not misconceptions:
        _add(
            "EXPLORE_ADVANCED_CONCEPT",
            next(iter(mastered_set)),
            68.0,
            ["Core concepts are mastered with no active misconceptions."],
            [f"mastered_count:{len(mastered_set)}"],
        )

    candidates.sort(key=lambda c: (-c["score"], c["action"]))
    return candidates


def select_next_best_action(
    learner_state: dict[str, Any],
    *,
    graph: ConceptGraph | None = None,
    available_lessons: list[dict[str, Any]] | None = None,
    previous_intervention_outcomes: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Select the single highest-scoring Next-Best-Learning-Action with alternatives."""
    ranked = score_candidate_actions(
        learner_state,
        graph=graph,
        available_lessons=available_lessons,
        previous_intervention_outcomes=previous_intervention_outcomes,
    )
    best = ranked[0] if ranked else {
        "action": "STUDY_NEW_CONCEPT",
        "topic": "Electric Charge",
        "score": 50.0,
        "reasons": ["Default starting concept when no prior records exist."],
        "supporting_evidence": ["cold_start"],
    }
    return {
        "selected_action": best["action"],
        "target_topic": best["topic"],
        "score": best["score"],
        "reasons": best["reasons"],
        "supporting_evidence": best["supporting_evidence"],
        "alternatives": ranked[1:4],
        "all_candidates": ranked,
    }
