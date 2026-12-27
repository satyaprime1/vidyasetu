"""Chronological evaluation comparing baseline time decay vs. adjusted retention predictor."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from ai.retention_engine.forgetting_model import (
    adjusted_retention_probability,
    baseline_exponential_decay,
)


def build_synthetic_longitudinal_dataset() -> list[dict[str, Any]]:
    """Create a labelled synthetic longitudinal dataset (explicitly synthetic for evaluation)."""
    base = datetime(2026, 11, 1, 10, 0, tzinfo=timezone.utc)
    # Each entry represents a chronological (history -> future delayed check) pair per student/concept.
    records = [
        {"student": "s1", "topic": "Electric Charge", "days_elapsed": 2, "initial_acc": 0.90, "revs": 2, "mistakes": 0, "difficulty": "easy", "actual_retained": 1},
        {"student": "s1", "topic": "Electric Current", "days_elapsed": 12, "initial_acc": 0.80, "revs": 0, "mistakes": 2, "difficulty": "medium", "actual_retained": 0},
        {"student": "s1", "topic": "Voltage", "days_elapsed": 15, "initial_acc": 0.65, "revs": 0, "mistakes": 3, "difficulty": "hard", "actual_retained": 0},
        {"student": "s2", "topic": "Resistance", "days_elapsed": 5, "initial_acc": 0.85, "revs": 1, "mistakes": 0, "difficulty": "medium", "actual_retained": 1},
        {"student": "s2", "topic": "Fractions", "days_elapsed": 18, "initial_acc": 0.70, "revs": 0, "mistakes": 2, "difficulty": "medium", "actual_retained": 0},
        {"student": "s3", "topic": "Linear Equations", "days_elapsed": 9, "initial_acc": 0.90, "revs": 2, "mistakes": 0, "difficulty": "medium", "actual_retained": 1},
        {"student": "s3", "topic": "Electric Charge", "days_elapsed": 20, "initial_acc": 0.75, "revs": 0, "mistakes": 1, "difficulty": "easy", "actual_retained": 0},
        {"student": "s4", "topic": "Voltage", "days_elapsed": 4, "initial_acc": 0.50, "revs": 0, "mistakes": 3, "difficulty": "hard", "actual_retained": 0},
        {"student": "s4", "topic": "Resistance", "days_elapsed": 10, "initial_acc": 0.85, "revs": 2, "mistakes": 0, "difficulty": "medium", "actual_retained": 1},
        {"student": "s5", "topic": "Photosynthesis", "days_elapsed": 14, "initial_acc": 0.95, "revs": 3, "mistakes": 0, "difficulty": "easy", "actual_retained": 1},
    ]
    for idx, row in enumerate(records):
        row["history_end"] = (base + timedelta(days=idx)).isoformat()
        row["eval_time"] = (base + timedelta(days=idx + row["days_elapsed"])).isoformat()
    return records


def evaluate_retention_models(
    dataset: list[dict[str, Any]] | None = None,
    *,
    threshold: float = 0.50,
) -> dict[str, Any]:
    """Evaluate baseline time-only decay vs. adjusted SM-2 decay without future leakage."""
    rows = dataset if dataset is not None else build_synthetic_longitudinal_dataset()
    if not rows:
        return {"sample_count": 0, "baseline": {}, "adjusted_model": {}}

    base_correct = 0
    adj_correct = 0
    base_brier = 0.0
    adj_brier = 0.0

    for row in rows:
        actual = int(row["actual_retained"])
        base_prob = baseline_exponential_decay(row["days_elapsed"])
        adj_prob = adjusted_retention_probability(
            days_elapsed=row["days_elapsed"],
            initial_accuracy=row["initial_acc"],
            successful_revisions=row["revs"],
            repeated_mistakes=row["mistakes"],
            difficulty=row["difficulty"],
        )["retention_probability"]

        base_pred = 1 if base_prob >= threshold else 0
        adj_pred = 1 if adj_prob >= threshold else 0
        if base_pred == actual:
            base_correct += 1
        if adj_pred == actual:
            adj_correct += 1

        base_brier += (base_prob - actual) ** 2
        adj_brier += (adj_prob - actual) ** 2

    n = len(rows)
    return {
        "dataset_type": "synthetic_chronological_split",
        "sample_count": n,
        "threshold": threshold,
        "baseline": {
            "name": "time_only_exponential_decay",
            "accuracy": round(base_correct / n, 3),
            "brier_score": round(base_brier / n, 4),
        },
        "adjusted_model": {
            "name": "adjusted_sm2_decay",
            "accuracy": round(adj_correct / n, 3),
            "brier_score": round(adj_brier / n, 4),
        },
    }
