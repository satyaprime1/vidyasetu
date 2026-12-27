"""Evidence-based exam readiness evaluator with insufficient-data protection."""

from __future__ import annotations

from typing import Any


def baseline_coverage_readiness(coverage_report: dict[str, Any]) -> float:
    """Simple baseline: readiness equals raw syllabus coverage percentage."""
    return float(coverage_report.get("coverage_percent") or 0.0)


def evaluate_exam_readiness(
    coverage_report: dict[str, Any],
    *,
    longitudinal_profile: dict[str, Any],
    retention_predictions: dict[str, Any],
    mock_exam_history: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Compute an explainable readiness index without fabricating exam scores."""
    topic_reports = coverage_report.get("topic_reports", [])
    total_topics = len(topic_reports)
    topics_with_evidence = [t for t in topic_reports if t.get("attempt_count", 0) >= 2]
    total_attempts = sum(t.get("attempt_count", 0) for t in topic_reports)

    if total_topics == 0 or len(topics_with_evidence) < 2 or total_attempts < 3:
        return {
            "readiness_status": "insufficient_evidence",
            "readiness_index": None,
            "readiness_band": "insufficient_evidence",
            "confidence": "low",
            "baseline_coverage_readiness": baseline_coverage_readiness(coverage_report),
            "strong_areas": coverage_report.get("strong_topics", []),
            "weak_areas": coverage_report.get("revision_topics", []),
            "syllabus_gaps": coverage_report.get("unstudied_topics", []),
            "topic_readiness": [],
            "evidence": [
                f"Only {len(topics_with_evidence)} topic(s) have >= 2 attempts ({total_attempts} total attempts); "
                "cannot compute a justified readiness index."
            ],
            "disclaimer": "Readiness index is an estimate of preparation, not a predicted exam score.",
        }

    # 1. Syllabus coverage component (0-100)
    coverage_score = float(coverage_report.get("coverage_percent") or 0.0)

    # 2. Mastery component across assessed topics (0-100), penalized slightly for unstudied syllabus
    assessed_accs = [
        float(t["recent_accuracy_percent"])
        for t in topic_reports
        if t.get("recent_accuracy_percent") is not None and t.get("attempt_count", 0) >= 1
    ]
    raw_mastery = (sum(assessed_accs) / len(assessed_accs)) if assessed_accs else 0.0
    mastery_score = raw_mastery * (len(assessed_accs) / total_topics)

    # 3. Retention stability component (0-100)
    ret_vals = [
        (1.0 - float(t["forgetting_risk"])) * 100.0
        for t in topic_reports
        if t.get("forgetting_risk") is not None
    ]
    retention_score = (sum(ret_vals) / len(ret_vals)) if ret_vals else 50.0

    # 4. Mock exam & prerequisite component (0-100)
    mocks = mock_exam_history or []
    if mocks:
        mock_pcts = [float(m.get("percentage") or 0.0) for m in mocks]
        mock_score = sum(mock_pcts) / len(mock_pcts)
    else:
        mock_score = mastery_score

    readiness_index = round(
        0.30 * coverage_score
        + 0.35 * mastery_score
        + 0.20 * retention_score
        + 0.15 * mock_score,
        1,
    )

    if readiness_index >= 75.0 and not coverage_report.get("revision_topics"):
        band = "exam_ready"
    elif readiness_index >= 50.0:
        band = "developing"
    else:
        band = "early_preparation"

    confidence = "high" if len(topics_with_evidence) >= max(3, total_topics // 2) else "moderate"

    topic_readiness = []
    for t in topic_reports:
        acc = t.get("recent_accuracy_percent")
        risk = t.get("forgetting_risk")
        if t["status"] == "Not Started":
            t_score = 0.0
        elif acc is None:
            t_score = 20.0
        else:
            ret_factor = (1.0 - risk) if risk is not None else 0.75
            t_score = round(acc * ret_factor, 1)
        topic_readiness.append({
            "topic": t["topic"],
            "chapter": t["chapter"],
            "status": t["status"],
            "topic_readiness_index": t_score,
        })

    return {
        "readiness_status": "evaluated",
        "readiness_index": readiness_index,
        "readiness_band": band,
        "confidence": confidence,
        "baseline_coverage_readiness": baseline_coverage_readiness(coverage_report),
        "components": {
            "coverage_score": round(coverage_score, 1),
            "mastery_score": round(mastery_score, 1),
            "retention_score": round(retention_score, 1),
            "mock_or_applied_score": round(mock_score, 1),
        },
        "strong_areas": coverage_report.get("strong_topics", []),
        "weak_areas": coverage_report.get("revision_topics", []),
        "syllabus_gaps": coverage_report.get("unstudied_topics", []),
        "topic_readiness": topic_readiness,
        "evidence": [
            f"Syllabus coverage: {coverage_score}% ({coverage_report.get('covered_topics')}/{total_topics} topics).",
            f"Assessed topic mastery (coverage-adjusted): {round(mastery_score, 1)}%.",
            f"Average retention stability: {round(retention_score, 1)}%.",
        ],
        "disclaimer": "Readiness index is an estimate of preparation, not a predicted exam score.",
    }
