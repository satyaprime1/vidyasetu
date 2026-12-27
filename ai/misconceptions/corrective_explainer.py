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


def verify_misconception_corrected(
    misconception: dict[str, Any],
    *,
    follow_up_answer: str | None = None,
    is_correct: bool | None = None,
) -> dict[str, Any]:
    """Evaluate whether a student's follow-up response resolves the misconception."""

    topic = str(misconception.get("topic") or "Concept")
    answer = (follow_up_answer or "").strip()

    if is_correct is True:
        return {
            "topic": topic,
            "status": "corrected",
            "reason": "Follow-up answer was evaluated as correct.",
            "next_action": f"Attempt a medium-difficulty question on {topic}.",
        }
    if is_correct is False:
        return {
            "topic": topic,
            "status": "persisting",
            "reason": "Follow-up answer remained incorrect.",
            "next_action": f"Review the corrective example for {topic} and try an easy question.",
        }
    if not answer or len(answer) < 3:
        return {
            "topic": topic,
            "status": "insufficient_evidence",
            "reason": "No substantive follow-up answer provided yet.",
            "next_action": f"Ask the student to answer the verification question for {topic}.",
        }

    # Check if student's follow-up still contains the original misconception trigger
    triggers = misconception.get("triggers") or ()
    lowered = answer.lower()
    if any(str(trig).lower() in lowered for trig in triggers):
        return {
            "topic": topic,
            "status": "persisting",
            "reason": "Follow-up response still reflects the original misconception pattern.",
            "next_action": f"Revisit the step-by-step explanation for {topic}.",
        }

    return {
        "topic": topic,
        "status": "insufficient_evidence",
        "reason": "Follow-up text does not repeat the misconception, but formal correctness requires quiz verification.",
        "next_action": f"Give one quick MCQ check on {topic}.",
    }
