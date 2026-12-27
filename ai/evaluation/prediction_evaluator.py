"""Predictive Learning Gap evaluation on a labelled synthetic student dataset."""

from __future__ import annotations

from typing import Any

from ai.cognitive_engine.concept_graph import build_class8_curriculum_graph
from ai.cognitive_engine.learning_gap_predictor import predict_learning_gaps

# Clearly labelled synthetic evaluation dataset (no real student records).
# Each record represents a held-out synthetic student with known ground-truth struggle.
SYNTHETIC_GAP_EVAL_DATASET: tuple[dict[str, Any], ...] = (
    {
        "student_id": "synthetic-s1",
        "target_concept": "Electric Current",
        "topic_profiles": [
            {"topic": "Electric Charge", "status": "needs_revision", "accuracy_percent": 35.0, "attempts": 3, "misses": 3},
        ],
        "ground_truth_struggle": True,
    },
    {
        "student_id": "synthetic-s2",
        "target_concept": "Electric Current",
        "topic_profiles": [
            {"topic": "Electric Charge", "status": "mastered", "accuracy_percent": 90.0, "attempts": 3, "misses": 0},
            {"topic": "Electric Current", "status": "mastered", "accuracy_percent": 85.0, "attempts": 2, "misses": 0},
        ],
        "ground_truth_struggle": False,
    },
    {
        "student_id": "synthetic-s3",
        "target_concept": "Force and Pressure",
        "topic_profiles": [
            {"topic": "Force", "status": "needs_revision", "accuracy_percent": 40.0, "attempts": 2, "misses": 2},
        ],
        "ground_truth_struggle": True,
    },
    {
        "student_id": "synthetic-s4",
        "target_concept": "Photosynthesis",
        "topic_profiles": [
            {"topic": "Cell Structure", "status": "mastered", "accuracy_percent": 95.0, "attempts": 3, "misses": 0},
            {"topic": "Photosynthesis", "status": "mastered", "accuracy_percent": 90.0, "attempts": 3, "misses": 0},
        ],
        "ground_truth_struggle": False,
    },
)


def _compute_metrics(y_true: list[bool], y_pred: list[bool]) -> dict[str, Any]:
    tp = sum(1 for t, p in zip(y_true, y_pred) if t and p)
    fp = sum(1 for t, p in zip(y_true, y_pred) if not t and p)
    tn = sum(1 for t, p in zip(y_true, y_pred) if not t and not p)
    fn = sum(1 for t, p in zip(y_true, y_pred) if t and not p)

    precision = round(tp / (tp + fp), 3) if (tp + fp) > 0 else 0.0
    recall = round(tp / (tp + fn), 3) if (tp + fn) > 0 else 0.0
    f1 = round((2 * precision * recall) / (precision + recall), 3) if (precision + recall) > 0 else 0.0

    return {
        "confusion_matrix": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        "precision": precision,
        "recall": recall,
        "f1_score": f1,
    }


def evaluate_gap_predictor(dataset: tuple[dict[str, Any], ...] = SYNTHETIC_GAP_EVAL_DATASET) -> dict[str, Any]:
    """Compare direct-only baseline vs graph-aware predictor on synthetic students."""

    graph = build_class8_curriculum_graph()
    y_true: list[bool] = []
    baseline_pred: list[bool] = []
    graph_pred: list[bool] = []

    for row in dataset:
        target = row["target_concept"]
        profiles = row["topic_profiles"]
        y_true.append(bool(row["ground_truth_struggle"]))

        # Simple baseline: only checks direct topic accuracy (misses prerequisite gaps)
        direct_map = {p["topic"]: p for p in profiles}
        direct = direct_map.get(target)
        baseline_pred.append(bool(direct and direct.get("status") == "needs_revision"))

        # Graph-aware predictor
        preds = {p["concept"]: p for p in predict_learning_gaps(concept_graph=graph, topic_profiles=profiles)}
        risk = preds.get(target, {}).get("risk_level", "insufficient_data")
        graph_pred.append(risk in {"medium", "high"})

    return {
        "dataset_label": "synthetic_test_data_only",
        "samples": len(dataset),
        "baseline_metrics": _compute_metrics(y_true, baseline_pred),
        "graph_predictor_metrics": _compute_metrics(y_true, graph_pred),
        "note": "Evaluated on synthetic test data; real-world predictive performance has not yet been established.",
    }
