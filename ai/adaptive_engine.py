"""Explainable rule-based adaptive learning engine grounded in real student records."""

from __future__ import annotations

from typing import Any


def analyze_student_performance(
    progress_records: list[dict[str, Any]] | None = None,
    quiz_attempts: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Analyze actual backend progress & quiz attempts to produce explainable recommendations.

    Never invents performance data and never claims psychological assessment.
    """

    progress_list = progress_records or []
    attempts_list = quiz_attempts or []

    incomplete_lessons: list[str] = []
    for rec in progress_list:
        if not isinstance(rec, dict):
            continue
        status = str(rec.get("status") or "").lower()
        lesson_id = str(rec.get("lesson_id") or "").strip()
        if lesson_id and status != "completed" and lesson_id not in incomplete_lessons:
            incomplete_lessons.append(lesson_id)

    topic_misses: dict[str, int] = {}
    lesson_scores: dict[str, list[float]] = {}
    lesson_subjects: dict[str, str] = {}
    topic_to_lesson: dict[str, str] = {}

    for attempt in attempts_list:
        if not isinstance(attempt, dict):
            continue
        score = attempt.get("score")
        total = attempt.get("total_questions")
        lesson_id = str(attempt.get("lesson_id") or "").strip()
        subject = str(attempt.get("subject") or "").strip()
        if lesson_id and subject:
            lesson_subjects[lesson_id] = subject

        if isinstance(score, (int, float)) and isinstance(total, (int, float)) and total > 0 and lesson_id:
            pct = (float(score) / float(total)) * 100.0
            lesson_scores.setdefault(lesson_id, []).append(pct)

        for wrong_topic in attempt.get("incorrect_topics") or []:
            t = str(wrong_topic).strip()
            if t:
                topic_misses[t] = topic_misses.get(t, 0) + 1
                if lesson_id:
                    topic_to_lesson.setdefault(t, lesson_id)

    repeatedly_incorrect_topics = sorted(
        [topic for topic, count in topic_misses.items() if count >= 2]
    )
    topics_needing_revision = sorted(set(topic_misses.keys()))

    weak_quiz_areas: list[str] = []
    recently_improved_topics: list[str] = []
    for lid, scores in lesson_scores.items():
        avg = sum(scores) / len(scores)
        if avg < 60.0:
            weak_quiz_areas.append(lid)
        if len(scores) >= 2 and scores[-1] - scores[0] >= 15.0:
            recently_improved_topics.append(lid)

    # Determine adaptive quiz difficulty from observed average quiz performance
    all_scores = [s for scores in lesson_scores.values() for s in scores]
    if not all_scores:
        recommended_difficulty = "easy"
    else:
        overall_avg = sum(all_scores) / len(all_scores)
        if overall_avg < 55.0:
            recommended_difficulty = "easy"
        elif overall_avg < 80.0:
            recommended_difficulty = "medium"
        else:
            recommended_difficulty = "hard"

    # Build explainable natural-language suggestions grounded in actual records
    suggestions: list[str] = []
    if repeatedly_incorrect_topics:
        joined = ", ".join(repeatedly_incorrect_topics)
        suggestions.append(
            f"You made repeated mistakes in {joined}. Try a simpler explanation and practice 5 more questions."
        )
    if weak_quiz_areas:
        joined = ", ".join(weak_quiz_areas)
        suggestions.append(
            f"Your average quiz score is below 60% in {joined}. "
            "Review the lesson summary before retaking the quiz."
        )
    if incomplete_lessons:
        joined = ", ".join(incomplete_lessons[:3])
        suggestions.append(f"Continue your incomplete lessons: {joined}.")
    if recently_improved_topics:
        joined = ", ".join(recently_improved_topics)
        suggestions.append(
            f"You have improved in {joined}. Try a challenging question or move to the next topic."
        )
    elif all_scores and not weak_quiz_areas and not repeatedly_incorrect_topics:
        suggestions.append("Strong quiz performance! You are ready to move to the next topic.")
    if not suggestions:
        suggestions.append("No weak areas recorded yet. Continue practising downloaded lessons.")

    structured_recommendations: list[dict[str, Any]] = []
    for topic in repeatedly_incorrect_topics:
        structured_recommendations.append(
            {
                "topic": topic,
                "recommendation": f"Revise {topic} with a simpler step-by-step explanation and practice 5 easy questions.",
                "reason": f"Repeated incorrect answers ({topic_misses[topic]}) recorded in recent quizzes.",
                "suggested_difficulty": "easy",
                "related_lesson": topic_to_lesson.get(topic),
            }
        )
    for lid in sorted(weak_quiz_areas):
        structured_recommendations.append(
            {
                "topic": lid,
                "recommendation": f"Revisit lesson {lid} before attempting another quiz.",
                "reason": "Average quiz score is below 60%.",
                "suggested_difficulty": "easy",
                "related_lesson": lid,
            }
        )
    for lid in incomplete_lessons:
        structured_recommendations.append(
            {
                "topic": lid,
                "recommendation": f"Complete the remaining sections of lesson {lid}.",
                "reason": "Lesson progress is not yet marked completed.",
                "suggested_difficulty": recommended_difficulty,
                "related_lesson": lid,
            }
        )
    for lid in sorted(recently_improved_topics):
        structured_recommendations.append(
            {
                "topic": lid,
                "recommendation": f"You have improved in {lid}. Try a challenging question or move to the next topic.",
                "reason": "Latest quiz score improved by at least 15 percentage points.",
                "suggested_difficulty": "hard",
                "related_lesson": lid,
            }
        )

    return {
        "repeatedly_incorrect_topics": repeatedly_incorrect_topics,
        "weak_quiz_areas": sorted(weak_quiz_areas),
        "uncompleted_lessons": incomplete_lessons,
        "topics_needing_revision": topics_needing_revision,
        "recently_improved_topics": sorted(recently_improved_topics),
        "recommended_difficulty": recommended_difficulty,
        "suggested_practice_topics": repeatedly_incorrect_topics or topics_needing_revision[:3],
        "suggestions": suggestions,
        "recommendations": structured_recommendations,
    }
