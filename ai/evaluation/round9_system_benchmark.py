"""Complete deterministic system benchmark across Rounds 6–9 AI engines."""

from __future__ import annotations

import time
from typing import Any

from ai.competency_passport.passport_engine import CompetencyPassportEngine
from ai.exam_intelligence.evaluation import evaluate_readiness_calibration
from ai.experiential_learning.virtual_lab_engine import run_simulation
from ai.learning_patterns.cohort_analyzer import discover_cohort_learning_patterns
from ai.multimodal_quality.content_consistency_checker import (
    audit_multimodal_package_consistency,
)
from ai.multimodal_studio.studio import AdaptiveMultimodalStudio
from ai.project_learning.evaluation import evaluate_project_learning_system
from ai.quality_engine.benchmark_runner import run_round7_benchmarks
from ai.retention_engine.evaluation import evaluate_retention_models


def run_complete_system_benchmark() -> dict[str, Any]:
    """Run deterministic benchmarks across Retention, Exam, Trust, Project, Lab & Passport."""
    t0 = time.perf_counter()

    retention_eval = evaluate_retention_models()
    readiness_eval = evaluate_readiness_calibration()
    trust_quality_eval = run_round7_benchmarks()
    project_eval = evaluate_project_learning_system()

    ohm_sim = run_simulation("ohms_law", {"voltage_v": 6.0, "resistance_ohm": 12.0})
    lab_ok = ohm_sim["ok"] and ohm_sim["outputs"]["current_a"] == 0.5

    lesson_txt = (
        "Electric current is the flow of electric charge through a closed circuit. "
        "Battery voltage pushes electric current through wires."
    )
    studio = AdaptiveMultimodalStudio()
    pkg = studio.build_learning_package(
        lesson_id="PHY_ELEC",
        title="Electricity",
        content=lesson_txt,
        root_concept="Electric Current",
        offline_mode=True,
    )
    mm_audit = audit_multimodal_package_consistency(pkg, original_lesson_content=lesson_txt)

    passport = CompetencyPassportEngine().generate_passport(
        student_id="bench_student",
        quiz_attempts=[
            {"topic": "Electric Charge", "score": 9, "total": 10},
            {"topic": "Electric Current", "score": 8, "total": 10},
        ],
    )
    cohort = discover_cohort_learning_patterns(
        [{"anon_id": f"b{i}", "topic": "Voltage", "score": 4, "total": 10} for i in range(6)],
        min_cohort_size=5,
    )

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    checks = {
        "retention_beats_baseline": retention_eval["adjusted_model"]["accuracy"] >= retention_eval["baseline"]["accuracy"],
        "readiness_beats_baseline": readiness_eval["evidence_readiness_accuracy"] >= readiness_eval["coverage_only_baseline_accuracy"],
        "trust_and_quality_passed": trust_quality_eval["trust_gate_passed"] and trust_quality_eval["multilingual_telugu_passed"],
        "project_safety_and_truthfulness": project_eval["safety_compliance_passed"] and project_eval["portfolio_truthfulness_passed"],
        "virtual_lab_deterministic": lab_ok,
        "multimodal_consistent": mm_audit["consistent"],
        "passport_validated": passport["verified_proficient_competencies"] >= 1,
        "cohort_privacy_preserved": cohort["ok"] and not cohort["individual_records_exposed"],
    }

    return {
        "benchmark_suite": "vidyasetu_rounds_6_to_9_deterministic",
        "all_benchmarks_passed": all(checks.values()),
        "latency_ms": elapsed_ms,
        "checks": checks,
        "details": {
            "retention": retention_eval,
            "readiness": readiness_eval,
            "trust_quality": trust_quality_eval,
            "project": project_eval,
        },
    }
