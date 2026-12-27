"""Feature B — Optimised Next-Best-Learning-Action Engine for VidyaSetu Round 10."""

from __future__ import annotations

from dataclasses import dataclass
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
    "DEVELOP_COMPETENCY",
    "EXPLORE_ADVANCED_CONCEPT",
)


@dataclass(frozen=True)
class DecisionPolicy:
    """Configurable, transparent decision policy for Next-Best-Action selection."""

    misconception_base_score: float = 92.0
    prerequisite_gap_score: float = 84.0
    active_recall_risk_score: float = 82.0
    weak_topic_practice_score: float = 78.0
    revision_risk_score: float = 76.0
    goal_alignment_bonus: float = 10.0
    outdated_evidence_penalty: float = 8.0
    ineffective_outcome_penalty: float = 25.0
    mastery_threshold_percent: float = 80.0
    weak_threshold_percent: float = 60.0
    tie_break_order: tuple[str, ...] = (
        "CORRECT_MISCONCEPTION",
        "REEXPLAIN_CONCEPT",
        "COMPLETE_ACTIVE_RECALL",
        "PRACTISE_WEAK_TOPIC",
        "REVISE_PREVIOUS_TOPIC",
        "STUDY_NEW_CONCEPT",
        "COMPLETE_VIRTUAL_EXPERIMENT",
        "ATTEMPT_MOCK_EXAM",
        "CONTINUE_PROJECT",
        "COMPLETE_ORAL_ASSESSMENT",
        "DEVELOP_COMPETENCY",
        "EXPLORE_ADVANCED_CONCEPT",
    )


def _effectiveness_penalty(
    action: str,
    topic: str | None,
    previous_outcomes: list[dict[str, Any]] | None,
    penalty_amount: float,
) -> float:
    """Penalize actions only when reliable prior outcome evidence shows they were ineffective."""
    if not previous_outcomes:
        return 0.0
    penalty = 0.0
    for outcome in previous_outcomes:
        if not isinstance(outcome, dict):
            continue
        if outcome.get("action") == action and (not topic or outcome.get("topic") == topic):
            cls = str(outcome.get("classification") or "").upper()
            if cls in {"INEFFECTIVE", "NOT_EFFECTIVE"}:
                penalty += penalty_amount
    return penalty


def score_candidate_actions(
    learner_state: dict[str, Any],
    *,
    graph: ConceptGraph | None = None,
    available_lessons: list[dict[str, Any]] | None = None,
    previous_intervention_outcomes: list[dict[str, Any]] | None = None,
    recent_actions: list[tuple[str, str | None]] | None = None,
    policy: DecisionPolicy | None = None,
) -> list[dict[str, Any]]:
    """Score candidate learning actions using transparent, configurable rules."""
    pol = policy or DecisionPolicy()
    cg = graph or build_class8_curriculum_graph()
    mastery = learner_state.get("topic_mastery", {})
    misconceptions = learner_state.get("identified_misconceptions", [])
    retention = learner_state.get("retention_estimates", {})
    exam_readiness = learner_state.get("exam_readiness", {})
    project_progress = learner_state.get("project_progress", {})
    preferences = learner_state.get("preferences", {})
    goals = learner_state.get("goals", [])
    completed_lessons = set(learner_state.get("completed_lessons", []))
    outdated_topics = set(learner_state.get("data_quality", {}).get("outdated_topics", []))

    high_risk_topics = list(retention.get("high_risk_topics", []))
    readiness_report = exam_readiness.get("readiness_report", {})
    readiness_status = str(readiness_report.get("readiness_status") or "")
    competency_profiles = learner_state.get("demonstrated_competencies", {}).get("competency_profiles", [])

    goal_topics = {str(g.get("topic") or g.get("target") or "").strip() for g in goals if isinstance(g, dict)}
    goal_types = {str(g.get("type") or "").lower() for g in goals if isinstance(g, dict)}
    preferred_mode = str(preferences.get("preferred_format") or "").lower()
    recent_set = set(recent_actions or [])

    mastered_set = {
        t for t, info in mastery.items()
        if info.get("predicted", {}).get("longitudinal_state") == "mastered"
        or (info.get("observed", {}).get("accuracy_percent") or 0) >= pol.mastery_threshold_percent
    }

    candidates: list[dict[str, Any]] = []

    def _add(action: str, topic: str | None, base_score: float, reasons: list[str], evidence: list[str]) -> None:
        # Avoid selecting actions with missing prerequisites (except diagnostic/remediation of prereqs themselves)
        if topic and topic in cg.nodes and action in {"STUDY_NEW_CONCEPT", "EXPLORE_ADVANCED_CONCEPT"}:
            missing = cg.find_missing_prerequisites(topic, mastered_set)
            if missing:
                return  # Gate blocked by missing prerequisites

        score = base_score
        if topic and topic in goal_topics:
            score += pol.goal_alignment_bonus
            reasons.append(f"Aligns with student goal '{topic}'.")
        if topic and topic in outdated_topics:
            score -= pol.outdated_evidence_penalty
            reasons.append(f"Evidence for '{topic}' is outdated; refresh recommended.")
        if (action, topic) in recent_set:
            score -= 12.0
            reasons.append("Slightly deprioritized to avoid repeating an immediate prior action.")
        penalty = _effectiveness_penalty(action, topic, previous_intervention_outcomes, pol.ineffective_outcome_penalty)
        if penalty > 0:
            score -= penalty
            reasons.append("Adjusted down because prior similar intervention was not effective.")

        candidates.append(
            {
                "action": action,
                "topic": topic,
                "score": round(max(0.0, score), 2),
                "reasons": reasons,
                "supporting_evidence": evidence,
            }
        )

    # 1. Misconception correction
    if misconceptions:
        first_misc = misconceptions[0]
        m_topic = first_misc.get("topic") or "Current Concept"
        _add(
            "CORRECT_MISCONCEPTION",
            m_topic,
            pol.misconception_base_score,
            [f"Active misconception detected in '{m_topic}'."],
            [f"misconception:{first_misc.get('id', 'detected')}"],
        )

    # 2. High forgetting risk -> Active Recall or Revision
    if high_risk_topics:
        top_risk = high_risk_topics[0]
        _add(
            "COMPLETE_ACTIVE_RECALL",
            top_risk,
            pol.active_recall_risk_score,
            [f"High forgetting risk predicted for '{top_risk}'."],
            [f"forgetting_risk:high:{top_risk}"],
        )
        _add(
            "REVISE_PREVIOUS_TOPIC",
            top_risk,
            pol.revision_risk_score,
            [f"Spaced revision needed to stabilize retention for '{top_risk}'."],
            [f"retention_schedule:{top_risk}"],
        )

    # 3. Weak topics & prerequisites
    weak_topics = [
        (t, info)
        for t, info in mastery.items()
        if (info.get("observed", {}).get("accuracy_percent") is not None and info["observed"]["accuracy_percent"] < pol.weak_threshold_percent)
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
                pol.prerequisite_gap_score,
                [f"Prerequisite '{prereq}' is not yet mastered before '{topic}'."],
                [f"prerequisite_gap:{prereq}->{topic}"],
            )
        else:
            _add(
                "PRACTISE_WEAK_TOPIC",
                topic,
                pol.weak_topic_practice_score,
                [f"Observed accuracy in '{topic}' is {acc}% (< {pol.weak_threshold_percent}%)."],
                [f"quiz_accuracy:{topic}={acc}%"],
            )
            if preferred_mode in {"visual", "audio", "multimodal"}:
                _add(
                    "REEXPLAIN_CONCEPT",
                    topic,
                    pol.weak_topic_practice_score + 2.0,
                    [f"Alternative {preferred_mode} explanation matches student preference for weak topic '{topic}'."],
                    [f"preference:{preferred_mode}", f"quiz_accuracy:{topic}={acc}%"],
                )

    # 4. Overconfident blind spots -> targeted active recall / practice
    blind_spots = (exam_readiness.get("confidence_calibration") or {}).get("overconfident_blind_spots", [])
    for bs in blind_spots[:2]:
        bs_topic = str(bs.get("topic") or "").strip() if isinstance(bs, dict) else str(bs).strip()
        if bs_topic:
            _add(
                "COMPLETE_ACTIVE_RECALL",
                bs_topic,
                83.0,
                [f"Overconfident blind spot detected in '{bs_topic}'; active recall verifies true mastery."],
                [f"overconfident_blind_spot:{bs_topic}"],
            )

    # 5. Exam readiness / Mock exam
    if "exam" in goal_types or readiness_status in {"partially_ready", "ready", "needs_practice"}:
        exam_score = 74.0 if "exam" in goal_types else 64.0
        if readiness_status == "not_ready":
            exam_score -= 15.0
        _add(
            "ATTEMPT_MOCK_EXAM",
            next(iter(goal_topics), None),
            exam_score,
            [f"Exam readiness status is '{readiness_status or 'pending'}'."],
            [f"readiness_status:{readiness_status or 'unknown'}"],
        )

    # 5. Virtual experiment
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

    # 7. Competency development & Oral assessment
    insufficient_comp = [
        c for c in competency_profiles if c.get("proficiency") in {"insufficient_evidence", "emerging"}
    ]
    if insufficient_comp:
        _add(
            "DEVELOP_COMPETENCY",
            next(iter(goal_topics), None),
            63.0,
            ["Competency profile shows emerging or insufficient evidence areas."],
            [f"competency_gaps:{len(insufficient_comp)}"],
        )
    if insufficient_comp or "oral" in preferred_mode:
        _add(
            "COMPLETE_ORAL_ASSESSMENT",
            next(iter(goal_topics), None),
            60.0 if "oral" not in preferred_mode else 72.0,
            ["Oral viva / teach-back provides direct competency evidence."],
            [f"competency_gaps:{len(insufficient_comp)}"],
        )

    # 8. Study new concept (prefer goal-aligned unstudied lesson, respecting prerequisite gate)
    unstudied_lesson_topic = None
    for lesson in available_lessons or []:
        if not isinstance(lesson, dict) or not lesson.get("id") or lesson["id"] in completed_lessons:
            continue
        cand_topic = str(lesson.get("topic") or lesson.get("title") or lesson["id"])
        if cand_topic in goal_topics:
            unstudied_lesson_topic = cand_topic
            break
        if unstudied_lesson_topic is None:
            unstudied_lesson_topic = cand_topic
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

    tie_rank = {act: idx for idx, act in enumerate(pol.tie_break_order)}
    candidates.sort(key=lambda c: (-c["score"], tie_rank.get(c["action"], 99), str(c.get("topic") or "")))
    return candidates


def select_next_best_action(
    learner_state: dict[str, Any],
    *,
    graph: ConceptGraph | None = None,
    available_lessons: list[dict[str, Any]] | None = None,
    previous_intervention_outcomes: list[dict[str, Any]] | None = None,
    recent_actions: list[tuple[str, str | None]] | None = None,
    policy: DecisionPolicy | None = None,
    require_evidence_when_empty: bool = False,
) -> dict[str, Any]:
    """Select the single highest-scoring Next-Best-Learning-Action with consistent tie-breaking."""
    has_history = learner_state.get("data_quality", {}).get("has_sufficient_history", False)
    if require_evidence_when_empty and not has_history and not learner_state.get("goals"):
        return {
            "selected_action": "INSUFFICIENT_EVIDENCE",
            "target_topic": None,
            "score": 0.0,
            "reasons": ["No learner history or explicit learning goals provided."],
            "supporting_evidence": [],
            "alternatives": [],
            "all_candidates": [],
        }

    ranked = score_candidate_actions(
        learner_state,
        graph=graph,
        available_lessons=available_lessons,
        previous_intervention_outcomes=previous_intervention_outcomes,
        recent_actions=recent_actions,
        policy=policy,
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
