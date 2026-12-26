"""Adaptive quiz generation, assessment sanitization, local grading, and recommendations."""

from __future__ import annotations

from typing import Any

from ai.adaptive_engine import analyze_student_performance
from ai.response_validator import parse_json_strict, validate_mcq_list

VALID_QUIZ_TYPES = {"concept_based", "application_based", "numerical", "revision_quiz", "topic_assessment"}

# Curated offline Class 8 question bank for zero-connectivity revision quizzes.
_OFFLINE_QUIZ_BANK: tuple[dict[str, Any], ...] = (
    {
        "keywords": ("cell", "కణం"),
        "question": "Which part is present in a plant cell but absent in an animal cell?",
        "options": ["Cell membrane", "Cell wall", "Nucleus", "Cytoplasm"],
        "correct_answer": "Cell wall",
        "explanation": "Plant cells have a rigid cell wall outside the cell membrane for support.",
        "difficulty": "easy",
        "topic": "Cell Structure",
    },
    {
        "keywords": ("photosynthesis", "కిరణజన్య"),
        "question": "Which gas is released by green plants during photosynthesis?",
        "options": ["Nitrogen", "Carbon dioxide", "Oxygen", "Hydrogen"],
        "correct_answer": "Oxygen",
        "explanation": "Plants use carbon dioxide and water in sunlight to make food and release oxygen.",
        "difficulty": "easy",
        "topic": "Photosynthesis",
    },
    {
        "keywords": ("friction", "ఘర్షణ"),
        "question": "Why are grooves made on the soles of shoes?",
        "options": [
            "To reduce weight",
            "To increase friction for better grip",
            "To decrease pressure",
            "To make shoes shiny",
        ],
        "correct_answer": "To increase friction for better grip",
        "explanation": "Grooves increase friction between the shoe and the floor so we do not slip.",
        "difficulty": "medium",
        "topic": "Friction",
    },
    {
        "keywords": ("force", "pressure", "బలం", "పీడనం"),
        "question": "If a force of 20 N acts on an area of 4 m^2, what is the pressure?",
        "options": ["80 Pa", "5 Pa", "16 Pa", "24 Pa"],
        "correct_answer": "5 Pa",
        "explanation": "Pressure = Force / Area = 20 N / 4 m^2 = 5 Pa.",
        "difficulty": "challenging",
        "topic": "Force and Pressure",
    },
    {
        "keywords": ("sound", "ధ్వని"),
        "question": "Through which of the following can sound NOT travel?",
        "options": ["Air", "Water", "Steel", "Vacuum"],
        "correct_answer": "Vacuum",
        "explanation": "Sound needs a material medium and cannot travel through a vacuum.",
        "difficulty": "easy",
        "topic": "Sound",
    },
    {
        "keywords": ("light", "reflection", "కాంతి", "పరావర్తనం"),
        "question": "If a light ray strikes a plane mirror at an incidence angle of 35 degrees, what is the angle of reflection?",
        "options": ["55 degrees", "35 degrees", "70 degrees", "90 degrees"],
        "correct_answer": "35 degrees",
        "explanation": "By the Law of Reflection, angle of incidence equals angle of reflection.",
        "difficulty": "medium",
        "topic": "Reflection of Light",
    },
    {
        "keywords": ("linear equation", "equation", "సమీకరణం"),
        "question": "Solve for x: 2x + 6 = 14",
        "options": ["x = 3", "x = 4", "x = 5", "x = 10"],
        "correct_answer": "x = 4",
        "explanation": "Subtract 6 from both sides: 2x = 8, then divide by 2: x = 4.",
        "difficulty": "easy",
        "topic": "Linear Equations",
    },
    {
        "keywords": ("percentage", "percent", "శాతం"),
        "question": "What is 25% of 80?",
        "options": ["15", "20", "25", "40"],
        "correct_answer": "20",
        "explanation": "25% of 80 = (25 / 100) x 80 = 20.",
        "difficulty": "medium",
        "topic": "Percentage",
    },
)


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

    return [
        {
            "question_id": item["question_id"],
            "question": item["question"],
            "options": item["options"],
            "difficulty": item["difficulty"],
            "topic": item["topic"],
        }
        for item in validated
    ]


def build_adaptive_quiz_prompt(
    *,
    topic: str,
    difficulty: str = "medium",
    quiz_type: str = "topic_assessment",
    count: int = 3,
    progress_records: list[dict[str, Any]] | None = None,
    quiz_attempts: list[dict[str, Any]] | None = None,
    incorrect_topics: list[str] | None = None,
) -> str:
    """Build an adaptive quiz generation prompt using actual student performance."""

    clean_diff = difficulty.strip().lower()
    if clean_diff not in {"easy", "medium", "hard", "challenging"}:
        clean_diff = "medium"

    clean_qtype = quiz_type.strip().lower()
    if clean_qtype not in VALID_QUIZ_TYPES:
        clean_qtype = "topic_assessment"

    selected_topic = topic.strip()
    if not selected_topic and incorrect_topics:
        selected_topic = str(incorrect_topics[0]).strip()
    if (progress_records or quiz_attempts) and not selected_topic:
        analysis = analyze_student_performance(progress_records, quiz_attempts)
        if analysis["suggested_practice_topics"]:
            selected_topic = analysis["suggested_practice_topics"][0]
        clean_diff = analysis["recommended_difficulty"]

    return (
        f"Generate {max(1, min(int(count), 10))} {clean_diff}-difficulty Class 8 "
        f"{clean_qtype.replace('_', ' ')} questions on '{selected_topic}'."
    )


def get_offline_quiz(
    topic: str,
    *,
    difficulty: str | None = None,
    assessment_mode: bool = False,
) -> list[dict[str, Any]]:
    """Retrieve validated offline MCQs for core Class 8 topics without calling Gemini."""

    q_lower = (topic or "").strip().lower()
    matches: list[dict[str, Any]] = []
    for item in _OFFLINE_QUIZ_BANK:
        if q_lower and not any(kw in q_lower or q_lower in item["topic"].lower() for kw in item["keywords"]):
            continue
        if difficulty and item["difficulty"] != difficulty.strip().lower():
            continue
        matches.append(
            {
                "question": item["question"],
                "options": item["options"],
                "correct_answer": item["correct_answer"],
                "explanation": item["explanation"],
                "difficulty": item["difficulty"],
                "topic": item["topic"],
            }
        )

    if not matches:
        return []
    return parse_practice_questions(matches, assessment_mode=assessment_mode)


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
    """Backward-compatible wrapper around analyze_student_performance."""

    analysis = analyze_student_performance(progress_records, quiz_attempts)
    return {
        "topics_requiring_revision": analysis["topics_needing_revision"],
        "repeated_difficulty_topics": analysis["repeatedly_incorrect_topics"],
        "low_score_lessons": analysis["weak_quiz_areas"],
        "incomplete_lessons": analysis["uncompleted_lessons"],
        "suggested_practice_topics": analysis["suggested_practice_topics"],
        "recently_improved_topics": analysis["recently_improved_topics"],
        "recommended_difficulty": analysis["recommended_difficulty"],
        "suggestions": analysis["suggestions"],
    }
