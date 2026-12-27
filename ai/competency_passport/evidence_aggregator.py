"""Validates and maps multimodal learning activities to measurable competencies."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from ai.competency_passport.competency_framework import COMPETENCY_DEFINITIONS


def _normalize_score(score: float | None, total: float | None) -> float | None:
    if score is None or total is None:
        return None
    try:
        s_val = float(score)
        t_val = float(total)
    except (TypeError, ValueError):
        return None
    if t_val <= 0:
        return None
    return max(0.0, min(1.0, s_val / t_val))


def aggregate_validated_evidence(
    *,
    quiz_attempts: list[dict[str, Any]] | None = None,
    subjective_evaluations: list[dict[str, Any]] | None = None,
    mock_exam_results: list[dict[str, Any]] | None = None,
    lab_results: list[dict[str, Any]] | None = None,
    what_if_results: list[dict[str, Any]] | None = None,
    project_milestones: list[dict[str, Any]] | None = None,
    project_evaluations: list[dict[str, Any]] | None = None,
    oral_viva_summaries: list[dict[str, Any]] | None = None,
    teach_back_results: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Aggregate only verified evidence per competency; reject unverified records."""
    evidence_by_comp: dict[str, list[dict[str, Any]]] = defaultdict(list)
    rejected_count = 0

    for q in quiz_attempts or []:
        norm = _normalize_score(q.get("score"), q.get("total"))
        if norm is None:
            rejected_count += 1
            continue
        evidence_by_comp["conceptual_understanding"].append({
            "source_type": "quiz",
            "topic": q.get("topic", "General"),
            "score_ratio": round(norm, 3),
        })

    for sub in subjective_evaluations or []:
        if sub.get("status") != "evaluated" or sub.get("marks_awarded") is None:
            rejected_count += 1
            continue
        norm = _normalize_score(sub.get("marks_awarded"), sub.get("max_marks"))
        if norm is None:
            rejected_count += 1
            continue
        target = "analytical_problem_solving" if sub.get("numeric_matched") is not None else "conceptual_understanding"
        evidence_by_comp[target].append({
            "source_type": "numerical_eval" if target == "analytical_problem_solving" else "subjective",
            "topic": sub.get("question", "Subjective"),
            "score_ratio": round(norm, 3),
        })

    for mock in mock_exam_results or []:
        pct = mock.get("percentage")
        if pct is None:
            rejected_count += 1
            continue
        evidence_by_comp["analytical_problem_solving"].append({
            "source_type": "mock_exam",
            "topic": mock.get("subject", "Exam"),
            "score_ratio": round(max(0.0, min(1.0, float(pct) / 100.0)), 3),
        })

    for lab in lab_results or []:
        if not lab.get("ok") or lab.get("evaluation") is None:
            rejected_count += 1
            continue
        ev = lab["evaluation"]
        norm = _normalize_score(ev.get("marks_awarded"), ev.get("max_marks"))
        if norm is not None:
            evidence_by_comp["scientific_inquiry"].append({
                "source_type": "virtual_lab",
                "topic": lab.get("experiment_id", "Lab"),
                "score_ratio": round(norm, 3),
            })

    for wif in what_if_results or []:
        if "prediction_correct" not in wif:
            rejected_count += 1
            continue
        evidence_by_comp["scientific_inquiry"].append({
            "source_type": "what_if",
            "topic": wif.get("scenario_id", "What-If"),
            "score_ratio": 1.0 if wif["prediction_correct"] else 0.0,
        })

    for ms in project_milestones or []:
        if not ms.get("completed"):
            rejected_count += 1
            continue
        cov = ms.get("concept_coverage")
        evidence_by_comp["practical_application"].append({
            "source_type": "project_milestone",
            "topic": ms.get("stage_id", "Milestone"),
            "score_ratio": round(float(cov if cov is not None else 0.75), 3),
        })

    for pe in project_evaluations or []:
        if pe.get("status") != "evaluated" or pe.get("score") is None:
            rejected_count += 1
            continue
        norm = _normalize_score(pe.get("score"), pe.get("max_score", 5.0))
        if norm is not None:
            evidence_by_comp["practical_application"].append({
                "source_type": "project_evaluation",
                "topic": "Project Reasoning",
                "score_ratio": round(norm, 3),
            })

    for viva in oral_viva_summaries or []:
        if not viva.get("completed_turns"):
            rejected_count += 1
            continue
        pct = float(viva.get("percentage") or 0.0) / 100.0
        evidence_by_comp["communication_and_teach_back"].append({
            "source_type": "oral_viva",
            "topic": viva.get("topic", "Viva"),
            "score_ratio": round(max(0.0, min(1.0, pct)), 3),
        })

    for tb in teach_back_results or []:
        if tb.get("status") != "evaluated":
            rejected_count += 1
            continue
        cov = float(tb.get("concept_coverage") or 0.0)
        evidence_by_comp["communication_and_teach_back"].append({
            "source_type": "teach_back",
            "topic": tb.get("topic", "Teach-Back"),
            "score_ratio": round(max(0.0, min(1.0, cov)), 3),
        })

    return {
        "evidence_by_competency": {k: evidence_by_comp.get(k, []) for k in COMPETENCY_DEFINITIONS},
        "total_validated_records": sum(len(v) for v in evidence_by_comp.values()),
        "rejected_unverified_records": rejected_count,
    }
