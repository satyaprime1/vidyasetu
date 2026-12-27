"""Detailed post-submission assessment feedback analyzer."""

from __future__ import annotations

from typing import Any

from ai.misconceptions.misconception_detector import detect_misconceptions


def analyze_submission_feedback(
    *,
    questions: list[dict[str, Any]],
    submitted_answers: dict[int, str],
) -> list[dict[str, Any]]:
    """Explain why each answer is right/wrong, which concept needs attention, and next practice."""

    feedback_items: list[dict[str, Any]] = []
    for idx, q in enumerate(questions):
        chosen = submitted_answers.get(idx)
        correct = q.get("correct_answer")
        topic = str(q.get("topic") or "Concept")
        explanation = str(q.get("explanation") or "")
        is_correct = chosen == correct

        if is_correct:
            feedback_items.append(
                {
                    "question_index": idx,
                    "topic": topic,
                    "is_correct": True,
                    "why_correct": explanation,
                    "why_incorrect": None,
                    "concept_needing_attention": None,
                    "next_practice": f"Try a higher-difficulty question on {topic}.",
                }
            )
        else:
            misc = detect_misconceptions(
                incorrect_attempts=[{"topic": topic, "selected_answer": chosen or ""}]
            )
            why_wrong = (
                misc[0]["misunderstanding"]
                if misc
                else f"Selected '{chosen}', which does not match the concept of {topic}."
            )
            feedback_items.append(
                {
                    "question_index": idx,
                    "topic": topic,
                    "is_correct": False,
                    "why_correct": explanation,
                    "why_incorrect": why_wrong,
                    "concept_needing_attention": topic,
                    "next_practice": f"Revise {topic} and attempt 3 easy practice questions.",
                }
            )
    return feedback_items
