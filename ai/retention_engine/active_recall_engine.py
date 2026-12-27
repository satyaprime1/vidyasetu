"""Active recall and retention reassessment built on existing quiz modules."""

from __future__ import annotations

from typing import Any

from ai.assessment.question_selector import select_questions_for_learner
from ai.quiz_generator import get_offline_quiz, parse_practice_questions


_LOCAL_RETENTION_RECALL_BANK: tuple[dict[str, Any], ...] = (
    {
        "topic": "Electric Charge",
        "question": "What happens when two objects with like electric charges are brought close together?",
        "options": ["They attract each other", "They repel each other", "They lose all charge", "They become magnetic"],
        "correct_answer": "They repel each other",
        "explanation": "Like charges repel each other, while opposite charges attract.",
        "difficulty": "easy",
    },
    {
        "topic": "Electric Current",
        "question": "What is electric current in a closed circuit?",
        "options": ["Flow of electric charge", "Stored heat energy", "Static charge at rest", "Magnetic friction"],
        "correct_answer": "Flow of electric charge",
        "explanation": "Electric current is the flow of electric charge through a conductor in a closed circuit.",
        "difficulty": "medium",
    },
    {
        "topic": "Voltage",
        "question": "What role does voltage (potential difference) play in an electric circuit?",
        "options": ["It blocks all charge", "It drives electric charge to flow", "It measures wire length", "It turns conductors into insulators"],
        "correct_answer": "It drives electric charge to flow",
        "explanation": "Voltage is the electrical potential difference that pushes charge through a circuit.",
        "difficulty": "medium",
    },
    {
        "topic": "Resistance",
        "question": "What does higher electrical resistance in a wire do to electric current for the same voltage?",
        "options": ["Increases current", "Opposes and reduces current", "Creates charge", "Removes voltage"],
        "correct_answer": "Opposes and reduces current",
        "explanation": "Resistance opposes the flow of electric charge, reducing current for a fixed voltage.",
        "difficulty": "medium",
    },
)


def generate_active_recall_set(
    topic: str,
    *,
    difficulty: str = "medium",
    limit: int = 3,
    question_pool: list[dict[str, Any]] | None = None,
    assessment_mode: bool = True,
) -> dict[str, Any]:
    """Build a short active-recall quiz without leaking answers in assessment_mode."""
    if question_pool:
        selected = select_questions_for_learner(
            question_pool,
            topic=topic,
            difficulty=difficulty,
            limit=limit,
        )
        questions = parse_practice_questions(selected, assessment_mode=assessment_mode)
    else:
        offline_questions = get_offline_quiz(
            topic,
            difficulty=difficulty,
            assessment_mode=assessment_mode,
        )
        if not offline_questions:
            matched_local = [
                dict(q)
                for q in _LOCAL_RETENTION_RECALL_BANK
                if topic.strip().lower() in q["topic"].lower() or q["topic"].lower() in topic.strip().lower()
            ]
            if matched_local:
                offline_questions = parse_practice_questions(matched_local, assessment_mode=assessment_mode)
        questions = offline_questions[: max(1, int(limit))]

    return {
        "topic": topic,
        "difficulty": difficulty,
        "assessment_mode": assessment_mode,
        "question_count": len(questions),
        "questions": questions,
        "source": "local_quiz_bank",
    }


def evaluate_active_recall(
    questions_with_answers: list[dict[str, Any]],
    submitted_answers: dict[str, str],
) -> dict[str, Any]:
    """Grade submitted active-recall answers and reveal explanations post-submission."""
    total = len(questions_with_answers)
    if total == 0:
        return {
            "score": 0,
            "total": 0,
            "accuracy_percent": 0.0,
            "results": [],
        }

    correct = 0
    results: list[dict[str, Any]] = []
    for idx, q in enumerate(questions_with_answers):
        qid = str(q.get("id") or q.get("question_id") or f"q_{idx + 1}")
        expected = str(q.get("correct_answer") or q.get("answer") or "").strip()
        given = str(submitted_answers.get(qid, "")).strip()
        is_right = bool(expected) and given.lower() == expected.lower()
        if is_right:
            correct += 1
        results.append({
            "question_id": qid,
            "question": q.get("question", ""),
            "submitted_answer": given,
            "correct_answer": expected,
            "is_correct": is_right,
            "explanation": q.get("explanation", ""),
        })

    return {
        "score": correct,
        "total": total,
        "accuracy_percent": round((correct / total) * 100.0, 1),
        "results": results,
    }
