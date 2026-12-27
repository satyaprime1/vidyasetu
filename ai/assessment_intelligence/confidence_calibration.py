"""Learner self-confidence tracking and calibration against actual accuracy."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

_CONFIDENCE_LABELS = {
    "low": 0.30,
    "medium": 0.60,
    "high": 0.90,
}


def normalize_confidence(value: Any) -> float | None:
    """Normalize confidence from 0-1 float, 1-5 Likert scale, 0-100%, or label."""
    if value is None:
        return None
    if isinstance(value, str):
        key = value.strip().lower()
        if key in _CONFIDENCE_LABELS:
            return _CONFIDENCE_LABELS[key]
        try:
            value = float(key)
        except ValueError:
            return None
    num = float(value)
    if 0.0 <= num <= 1.0:
        return num
    if 1.0 < num <= 5.0:
        return (num - 1.0) / 4.0
    if 5.0 < num <= 100.0:
        return num / 100.0
    return None


def _extract_accuracy(record: dict[str, Any]) -> float | None:
    if "accuracy" in record and record["accuracy"] is not None:
        val = float(record["accuracy"])
        return val / 100.0 if val > 1.0 else max(0.0, min(1.0, val))
    if "score" in record and "total" in record and record["total"]:
        return max(0.0, min(1.0, float(record["score"]) / float(record["total"])))
    if "is_correct" in record and record["is_correct"] is not None:
        return 1.0 if bool(record["is_correct"]) else 0.0
    return None


def analyze_confidence_calibration(
    confidence_records: list[dict[str, Any]] | None,
) -> dict[str, Any]:
    """Compare student self-assessed confidence against actual assessment accuracy."""
    records = confidence_records or []
    by_topic: dict[str, list[tuple[float, float]]] = defaultdict(list)

    for rec in records:
        conf = normalize_confidence(rec.get("confidence"))
        acc = _extract_accuracy(rec)
        if conf is None or acc is None:
            continue
        topic = str(rec.get("topic") or "General").strip()
        by_topic[topic].append((conf, acc))

    topic_calibrations: list[dict[str, Any]] = []
    overconfident_topics: list[str] = []
    underconfident_topics: list[str] = []
    all_pairs: list[tuple[float, float]] = []

    for topic in sorted(by_topic):
        pairs = by_topic[topic]
        all_pairs.extend(pairs)
        n = len(pairs)
        mean_conf = sum(c for c, _ in pairs) / n * 100.0
        mean_acc = sum(a for _, a in pairs) / n * 100.0
        gap = round(mean_conf - mean_acc, 1)

        if n < 2:
            status = "insufficient_evidence"
        elif gap >= 15.0:
            status = "overconfident"
            overconfident_topics.append(topic)
        elif gap <= -15.0:
            status = "underconfident"
            underconfident_topics.append(topic)
        else:
            status = "well_calibrated"

        topic_calibrations.append({
            "topic": topic,
            "sample_count": n,
            "mean_confidence_percent": round(mean_conf, 1),
            "mean_accuracy_percent": round(mean_acc, 1),
            "calibration_gap_percent": gap,
            "calibration_status": status,
        })

    if not all_pairs:
        return {
            "overall_status": "insufficient_evidence",
            "total_paired_records": 0,
            "expected_calibration_error": None,
            "overconfident_blind_spots": [],
            "underconfident_topics": [],
            "topic_calibrations": [],
        }

    ece = sum(abs(c - a) for c, a in all_pairs) / len(all_pairs)
    overall_conf = sum(c for c, _ in all_pairs) / len(all_pairs) * 100.0
    overall_acc = sum(a for _, a in all_pairs) / len(all_pairs) * 100.0
    overall_gap = round(overall_conf - overall_acc, 1)

    if len(all_pairs) < 2:
        overall_status = "insufficient_evidence"
    elif overall_gap >= 15.0:
        overall_status = "overconfident"
    elif overall_gap <= -15.0:
        overall_status = "underconfident"
    else:
        overall_status = "well_calibrated"

    return {
        "overall_status": overall_status,
        "total_paired_records": len(all_pairs),
        "mean_confidence_percent": round(overall_conf, 1),
        "mean_accuracy_percent": round(overall_acc, 1),
        "calibration_gap_percent": overall_gap,
        "expected_calibration_error": round(ece, 4),
        "overconfident_blind_spots": overconfident_topics,
        "underconfident_topics": underconfident_topics,
        "topic_calibrations": topic_calibrations,
    }
