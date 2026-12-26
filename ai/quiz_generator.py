"""Structured quiz parsing, assessment-mode sanitization, and adaptive revision advisor."""

from __future__ import annotations

from typing import Any

from ai.response_validator import parse_json_strict, validate_mcq_list


def parse_practice_questions(
    raw_output: str | list[dict[str, Any]],
    *,
    assessment_mode: bool = False,
) -> list[dict[str, Any]]:
    """Parse and validate MCQs; hide answers/explanations in assessment_mode."""

    parsed = parse_json_strict(raw_output) if isinstance(raw_output, str) else raw_output
    validated = validate_mcq_list(parsed)

    if not assessment_mode:
        return validated

    sanitized: list[dict[str, Any]] = []
    for item in validated:
        sanitized.append(
            {
                "question": item["question"],
                "options": item["options"],
                "difficulty": item["difficulty"],
                "topic": item["topic"],
            }
        )
    return sanitized


def grade_quiz_attempt(
    questions: list[dict[str, Any]],
    submitted_answers: dict[int, str],
) -> dict[str, Any]:
    """Grade a student's quiz attempt locally and reveal explanations after submission."""

    validated = validate_mcq_list(questions)
    correct_count = 0
    details: list[dict[str, Any]] = []

    for idx, q in enumerate(validated):
        chosen = submitted_answers.get(idx)
        is_correct = chosen == q["correct_answer"]
        if is_correct:
            correct_count += 1
        details.append(
            {
                "question_index": idx,
                "topic": q["topic"],
                "selected_answer": chosen,
                "correct_answer": q["correct_answer"],
                "is_correct": is_correct,
                "explanation": q["explanation"],
            }
        )

    total = len(validated)
    score_percent = round((correct_count / total) * 100, 1) if total > 0 else 0.0
    return {
        "score": correct_count,
        "total_questions": total,
        "score_percent": score_percent,
        "results": details,
    }


def recommend_revision_topics(
    progress_records: list[dict[str, Any]] | None = None,
    quiz_attempts: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Rule-based revision recommendations from actual student progress & quiz attempts.

    Never invents performance data and never diagnoses learning abilities.
    """

    progress_list = progress_records or []
    attempts_list = quiz_attempts or []

    incomplete_lessons: list[str] = []
    for rec in progress_list:
        if not isinstance(rec, dict):
            continue
        status = str(rec.get("status") or "").lower()
        lesson_id = str(rec.get("lesson_id") or "").strip()
        if lesson_id and status != "completed":
            incomplete_lessons.append(lesson_id)

    topic_misses: dict[str, int] = {}
    low_score_lessons: list[str] = []

    for attempt in attempts_list:
        if not isinstance(attempt, dict):
            continue
        score = attempt.get("score", 0)
        total = attempt.get("total_questions", 0)
        lesson_id = str(attempt.get("lesson_id") or "").strip()
        if isinstance(score, (int, float)) and isinstance(total, (int, float)) and total > 0:
            if (score / total) < 0.6 and lesson_id and lesson_id not in low_score_lessons:
                low_score_lessons.append(lesson_id)

        for wrong_topic in attempt.get("incorrect_topics") or []:
            t = str(wrong_topic).strip()
            if t:
                topic_misses[t] = topic_misses.get(t, 0) + 1

    repeated_difficulty_topics = sorted(
        [topic for topic, count in topic_misses.items() if count >= 2]
    )
    revision_topics = sorted(set(topic_misses.keys()))

    return {
        "topics_requiring_revision": revision_topics,
        "repeated_difficulty_topics": repeated_difficulty_topics,
        "low_score_lessons": low_score_lessons,
        "incomplete_lessons": incomplete_lessons,
        "suggested_practice_topics": repeated_difficulty_topics or revision_topics[:3],
    }
