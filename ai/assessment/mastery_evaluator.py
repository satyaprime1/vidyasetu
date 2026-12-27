"""Conservative mastery evaluator that refuses formal mastery claims on insufficient data."""

from __future__ import annotations

from typing import Any


def evaluate_mastery(
    topic: str,
    scores_percent: list[float],
    *,
    min_attempts: int = 2,
) -> dict[str, Any]:
    """Evaluate topic mastery conservatively from observed attempt scores."""

    if len(scores_percent) < min_attempts:
        return {
            "topic": topic,
            "mastery_level": "insufficient_evidence",
            "average_percent": round(sum(scores_percent) / len(scores_percent), 1) if scores_percent else None,
            "attempts": len(scores_percent),
            "reason": f"At least {min_attempts} attempts are required before evaluating mastery.",
        }

    avg = round(sum(scores_percent) / len(scores_percent), 1)
    if avg >= 85.0:
        level = "mastered"
        reason = f"Average score {avg}% across {len(scores_percent)} attempts meets mastery threshold (>= 85%)."
    elif avg >= 60.0:
        level = "proficient"
        reason = f"Average score {avg}% across {len(scores_percent)} attempts shows steady progress."
    else:
        level = "needs_revision"
        reason = f"Average score {avg}% across {len(scores_percent)} attempts indicates revision is needed."

    return {
        "topic": topic,
        "mastery_level": level,
        "average_percent": avg,
        "attempts": len(scores_percent),
        "reason": reason,
    }
