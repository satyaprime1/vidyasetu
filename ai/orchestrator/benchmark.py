"""Phase 14 — Repeatable Evaluation & Benchmarking for Round 10 Orchestrator."""

from __future__ import annotations

import time
from typing import Any

from ai.orchestrator.engine import LearningJourneyOrchestrator


def run_orchestrator_benchmark() -> dict[str, Any]:
    """Evaluate Round 10 orchestrator vs a static baseline across curriculum & edge scenarios."""
    scenarios: list[dict[str, Any]] = [
        {
            "label": "synthetic_misconception_force_pressure",
            "expected_action": "CORRECT_MISCONCEPTION",
            "kwargs": {
                "student_id": "syn-1",
                "quiz_attempts": [{"topic": "Force and Pressure", "score": 2, "total_questions": 5}],
                "student_text": "pressure = force * area",
            },
        },
        {
            "label": "synthetic_misconception_photosynthesis",
            "expected_action": "CORRECT_MISCONCEPTION",
            "kwargs": {
                "student_id": "syn-2",
                "quiz_attempts": [{"topic": "Photosynthesis", "score": 2, "total_questions": 5}],
                "student_text": "plants release co2 in photosynthesis",
            },
        },
        {
            "label": "synthetic_prerequisite_gap_electricity",
            "expected_action": "REEXPLAIN_CONCEPT",
            "kwargs": {
                "student_id": "syn-3",
                "quiz_attempts": [
                    {"topic": "Electric Current", "score": 1, "total_questions": 5},
                    {"topic": "Electric Current", "score": 1, "total_questions": 5},
                ],
            },
        },
        {
            "label": "synthetic_prerequisite_gap_math_fractions",
            "expected_action": "REEXPLAIN_CONCEPT",
            "kwargs": {
                "student_id": "syn-4",
                "quiz_attempts": [
                    {"topic": "Linear Equations", "score": 1, "total_questions": 5},
                    {"topic": "Linear Equations", "score": 2, "total_questions": 5},
                ],
            },
        },
        {
            "label": "synthetic_cold_start_student",
            "expected_action": "STUDY_NEW_CONCEPT",
            "kwargs": {
                "student_id": "syn-5",
                "goals": [{"goal_id": "g1", "title": "Start Electricity", "topic": "Electric Charge", "importance": 5}],
            },
        },
        {
            "label": "synthetic_mastered_student",
            "expected_action": "EXPLORE_ADVANCED_CONCEPT",
            "kwargs": {
                "student_id": "syn-6",
                "quiz_attempts": [
                    {"topic": "Electric Charge", "score": 5, "total_questions": 5},
                    {"topic": "Electric Charge", "score": 5, "total_questions": 5},
                ],
            },
        },
        {
            "label": "synthetic_conflict_resolution_retention_vs_exam",
            "expected_action": "REVISE_PREVIOUS_TOPIC",
            "kwargs": {
                "student_id": "syn-7",
                "quiz_attempts": [{"topic": "Electric Charge", "score": 3, "total_questions": 5}],
                "engine_recommendations": [
                    {"engine": "retention", "action": "REVISE_PREVIOUS_TOPIC", "topic": "Electric Charge", "confidence": 0.85, "evidence": ["forgetting_risk:high"]},
                    {"engine": "exam", "action": "ATTEMPT_MOCK_EXAM", "topic": "Electric Current", "confidence": 0.75, "evidence": ["exam_soon"]},
                ],
            },
        },
        {
            "label": "synthetic_overconfident_blind_spot",
            "expected_action": "COMPLETE_ACTIVE_RECALL",
            "kwargs": {
                "student_id": "syn-8",
                "quiz_attempts": [{"topic": "Electric Charge", "score": 5, "total_questions": 5}],
                "confidence_records": [
                    {"topic": "Electric Charge", "confidence": 0.95, "is_correct": False},
                    {"topic": "Electric Charge", "confidence": 0.90, "is_correct": False},
                ],
            },
        },
    ]

    orch = LearningJourneyOrchestrator()
    t0 = time.perf_counter()
    results: list[dict[str, Any]] = []
    hits = 0
    baseline_hits = 0

    for sc in scenarios:
        out = orch.orchestrate(**sc["kwargs"], offline_mode=True)
        # Effective selected action reflects conflict resolution when present
        actual = (
            out["conflict_resolution"]["selected_recommendation"]["action"]
            if out.get("conflict_resolution") and not out["conflict_resolution"].get("abstained")
            else out["next_best_action"]["selected_action"]
        )
        matched = actual == sc["expected_action"]
        if matched:
            hits += 1
        if sc["expected_action"] == "STUDY_NEW_CONCEPT":
            baseline_hits += 1
        results.append(
            {
                "scenario": sc["label"],
                "expected_action": sc["expected_action"],
                "actual_action": actual,
                "matched": matched,
                "latency_ms": out["latency_ms"],
                "gemini_called": out["gemini_called"],
            }
        )

    t_cache0 = time.perf_counter()
    cached_out = orch.orchestrate(**scenarios[0]["kwargs"], offline_mode=True)
    cache_ms = round((time.perf_counter() - t_cache0) * 1000.0, 3)

    total_ms = round((time.perf_counter() - t0) * 1000.0, 3)
    return {
        "scenario_count": len(scenarios),
        "orchestrator_accuracy": round(hits / len(scenarios), 2),
        "static_baseline_accuracy": round(baseline_hits / len(scenarios), 2),
        "total_latency_ms": total_ms,
        "repeat_state_cache_hit": cached_out["learner_state"]["state_cache_hit"],
        "repeat_call_latency_ms": cache_ms,
        "gemini_calls": 0,
        "results": results,
    }
