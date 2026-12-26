"""Generates structured corrective explanations for detected misconceptions."""

from __future__ import annotations

from typing import Any


def generate_corrective_explanation(
    misconception: dict[str, Any],
    *,
    language: str = "en",
) -> dict[str, Any]:
    """Build a structured corrective response (why wrong, right concept, example, follow-up)."""

    topic = str(misconception.get("topic") or "Concept")
    misunderstanding = str(misconception.get("misunderstanding") or "")
    correct = str(misconception.get("correct_concept") or "")
    example = str(misconception.get("example") or "")
    follow_up = str(misconception.get("follow_up_question") or "")
    practice = str(misconception.get("recommended_practice") or f"Revise {topic}.")

    if language == "te":
        summary = (
            f"[{topic} సవరణ వివరణ]\n"
            f"- సాధారణ అపోహ: {misunderstanding}\n"
            f"- సరైన భావన: {correct}\n"
            f"- ఉదాహరణ: {example}\n"
            f"- తదుపరి ప్రశ్న: {follow_up}"
        )
    else:
        summary = (
            f"[{topic} Corrective Explanation]\n"
            f"- Why this reasoning is incorrect: {misunderstanding}\n"
            f"- Correct concept: {correct}\n"
            f"- Example: {example}\n"
            f"- Follow-up check: {follow_up}"
        )

    return {
        "topic": topic,
        "confidence": misconception.get("confidence", "possible_misunderstanding"),
        "explanation_text": summary,
        "correct_concept": correct,
        "example": example,
        "follow_up_question": follow_up,
        "recommended_practice": practice,
    }
