"""Readiness calibration evaluation comparing coverage-only baseline vs. evidence-based readiness."""

from __future__ import annotations

from typing import Any


def evaluate_readiness_calibration() -> dict[str, Any]:
    """Compare simple coverage-only baseline against evidence-based readiness on synthetic students."""
    # Labelled synthetic students: (coverage_pct, mastery_pct, retention_pct, mock_pct, actual_ready_score)
    synthetic_students = [
        {"id": "st1", "coverage": 100.0, "mastery": 42.0, "retention": 40.0, "mock": 45.0, "actual_ready": 0},
        {"id": "st2", "coverage": 80.0, "mastery": 85.0, "retention": 82.0, "mock": 84.0, "actual_ready": 1},
        {"id": "st3", "coverage": 90.0, "mastery": 48.0, "retention": 35.0, "mock": 40.0, "actual_ready": 0},
        {"id": "st4", "coverage": 70.0, "mastery": 78.0, "retention": 75.0, "mock": 76.0, "actual_ready": 1},
        {"id": "st5", "coverage": 50.0, "mastery": 55.0, "retention": 60.0, "mock": 52.0, "actual_ready": 0},
        {"id": "st6", "coverage": 90.0, "mastery": 88.0, "retention": 86.0, "mock": 90.0, "actual_ready": 1},
    ]

    base_correct = 0
    model_correct = 0
    for st in synthetic_students:
        base_pred = 1 if st["coverage"] >= 70.0 else 0
        readiness_idx = (
            0.30 * st["coverage"]
            + 0.35 * st["mastery"]
            + 0.20 * st["retention"]
            + 0.15 * st["mock"]
        )
        model_pred = 1 if readiness_idx >= 65.0 else 0
        if base_pred == st["actual_ready"]:
            base_correct += 1
        if model_pred == st["actual_ready"]:
            model_correct += 1

    n = len(synthetic_students)
    return {
        "dataset_type": "synthetic_readiness_calibration",
        "sample_count": n,
        "coverage_only_baseline_accuracy": round(base_correct / n, 3),
        "evidence_readiness_accuracy": round(model_correct / n, 3),
    }
