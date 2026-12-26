"""Evidence strength analyzer for learner knowledge profiling."""

from __future__ import annotations

from typing import Any


def assess_evidence_confidence(attempts: int, misses: int) -> dict[str, str]:
    """Classify confidence level in a topic assessment from observed attempt counts."""

    total_signals = max(int(attempts), int(misses))
    if total_signals < 2:
        return {
            "confidence": "low",
            "reason": f"Only {total_signals} recorded signal(s); insufficient evidence for a firm conclusion.",
        }
    if total_signals >= 4:
        return {
            "confidence": "high",
            "reason": f"Based on {total_signals} recorded quiz/mistake signals.",
        }
    return {
        "confidence": "moderate",
        "reason": f"Based on {total_signals} recorded quiz/mistake signals.",
    }
