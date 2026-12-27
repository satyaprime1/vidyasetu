"""Intelligent knowledge retention and forgetting-risk predictor."""

from __future__ import annotations

from typing import Any

from ai.retention_engine.forgetting_model import (
    adjusted_retention_probability,
    baseline_exponential_decay,
)


def _risk_band(forgetting_risk: float, attempt_count: int) -> str:
    if attempt_count < 2:
        return "uncertain"
    if forgetting_risk >= 0.60:
        return "high"
    if forgetting_risk >= 0.30:
        return "medium"
    return "low"


def _prediction_confidence(attempt_count: int, has_timestamps: bool) -> str:
    if attempt_count < 2 or not has_timestamps:
        return "low"
    if attempt_count <= 3:
        return "moderate"
    return "high"


def predict_concept_retention(
    concept_profile: dict[str, Any],
    *,
    difficulty: str = "medium",
) -> dict[str, Any]:
    """Predict retention probability and forgetting risk for a single concept profile."""
    topic = str(concept_profile.get("topic") or "General")
    attempts = int(concept_profile.get("attempt_count") or 0)
    days_elapsed = concept_profile.get("days_since_last_activity")
    has_timestamps = days_elapsed is not None
    effective_days = float(days_elapsed) if has_timestamps else 0.0

    recent_acc = float(concept_profile.get("recent_accuracy_percent") or 0.0) / 100.0
    revisions = int(concept_profile.get("successful_revisions") or 0)
    mistakes = int(concept_profile.get("repeated_mistakes") or 0)

    if attempts < 2:
        return {
            "topic": topic,
            "cold_start": True,
            "retention_probability": None,
            "forgetting_risk": None,
            "baseline_retention": None,
            "risk_band": "uncertain",
            "confidence": "low",
            "memory_stability_days": None,
            "days_elapsed": days_elapsed,
            "evidence": [
                f"Insufficient evidence ({attempts} attempt(s)); avoiding strong forgetting prediction."
            ],
        }

    baseline_ret = baseline_exponential_decay(effective_days)
    adjusted = adjusted_retention_probability(
        days_elapsed=effective_days,
        initial_accuracy=recent_acc,
        successful_revisions=revisions,
        repeated_mistakes=mistakes,
        difficulty=difficulty,
    )

    risk = adjusted["forgetting_risk"]
    band = _risk_band(risk, attempts)
    confidence = _prediction_confidence(attempts, has_timestamps)

    evidence = [
        f"Days since last activity: {round(effective_days, 1) if has_timestamps else 'unknown'}.",
        f"Recent accuracy: {round(recent_acc * 100, 1)}% across {attempts} attempts.",
        f"Successful revisions: {revisions}; repeated mistakes: {mistakes}.",
        f"Estimated memory stability: {adjusted['memory_stability_days']} day(s).",
    ]
    if not has_timestamps:
        evidence.append("Timestamps missing; confidence downgraded to low.")

    return {
        "topic": topic,
        "cold_start": False,
        "retention_probability": adjusted["retention_probability"],
        "forgetting_risk": risk,
        "baseline_retention": baseline_ret,
        "risk_band": band,
        "confidence": confidence,
        "memory_stability_days": adjusted["memory_stability_days"],
        "days_elapsed": round(effective_days, 2) if has_timestamps else None,
        "evidence": evidence,
    }


def predict_retention_for_profile(
    longitudinal_profile: dict[str, Any],
    *,
    difficulty_map: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Predict retention across all concepts in a longitudinal profile."""
    diff_map = difficulty_map or {}
    predictions = [
        predict_concept_retention(
            cp,
            difficulty=diff_map.get(cp["topic"], "medium"),
        )
        for cp in longitudinal_profile.get("concept_profiles", [])
    ]
    high_risk = [p["topic"] for p in predictions if p["risk_band"] == "high"]
    medium_risk = [p["topic"] for p in predictions if p["risk_band"] == "medium"]
    uncertain = [p["topic"] for p in predictions if p["risk_band"] == "uncertain"]

    return {
        "reference_time": longitudinal_profile.get("reference_time"),
        "predictions": predictions,
        "summary": {
            "high_risk_topics": high_risk,
            "medium_risk_topics": medium_risk,
            "uncertain_topics": uncertain,
        },
    }
