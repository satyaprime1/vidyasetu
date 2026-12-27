"""Personalized learning-path generator respecting prerequisites and mastery."""

from __future__ import annotations

from typing import Any

from ai.profiling.learner_profile import build_learner_profile


def generate_learning_path(
    *,
    progress_records: list[dict[str, Any]] | None = None,
    quiz_attempts: list[dict[str, Any]] | None = None,
    current_lesson: str | None = None,
    available_lessons: list[dict[str, Any]] | None = None,
    lesson_dependencies: dict[str, list[str]] | None = None,
    learning_goal: str | None = None,
) -> dict[str, Any]:
    """Generate an explainable, prerequisite-aware study sequence."""

    profile = build_learner_profile(progress_records, quiz_attempts)
    completed = set(profile["completed_lessons"])
    deps = lesson_dependencies or {}

    concepts_to_revise: list[dict[str, Any]] = []
    lessons_to_revisit: list[str] = []
    mastered_topics: set[str] = set()

    for tp in profile["topic_profiles"]:
        if tp["status"] == "mastered":
            mastered_topics.add(tp["topic"])
        elif tp["status"] in {"needs_revision", "developing"}:
            concepts_to_revise.append(
                {
                    "topic": tp["topic"],
                    "reason": tp["evidence"],
                    "recommended_action": tp["recommended_action"],
                    "related_lesson": tp["related_lesson"],
                }
            )
            if tp["related_lesson"] and tp["related_lesson"] not in lessons_to_revisit:
                lessons_to_revisit.append(tp["related_lesson"])

    # Determine next lessons respecting prerequisites and skipping already completed/mastered ones
    next_topics: list[dict[str, Any]] = []
    for lesson in available_lessons or []:
        lid = str(lesson.get("id") or "").strip()
        title = str(lesson.get("title") or lid).strip()
        if not lid or lid in completed:
            continue
        prereqs = deps.get(lid, [])
        unmet = [p for p in prereqs if p not in completed]
        if unmet:
            for p in unmet:
                if p not in lessons_to_revisit:
                    lessons_to_revisit.append(p)
            continue
        next_topics.append(
            {
                "lesson_id": lid,
                "title": title,
                "reason": "Prerequisites satisfied and lesson not yet completed.",
            }
        )

    if any(tp["status"] == "needs_revision" for tp in profile["topic_profiles"]):
        suggested_difficulty = "easy"
    elif any(tp["status"] == "developing" for tp in profile["topic_profiles"]):
        suggested_difficulty = "medium"
    elif mastered_topics:
        suggested_difficulty = "hard"
    else:
        suggested_difficulty = "easy"

    checkpoints = [
        {
            "step": 1,
            "goal": "Revise weak concepts" if concepts_to_revise else "Study current lesson",
            "target": [c["topic"] for c in concepts_to_revise] or ([current_lesson] if current_lesson else []),
        },
        {
            "step": 2,
            "goal": f"Complete {suggested_difficulty}-difficulty practice quiz",
            "target": [c["topic"] for c in concepts_to_revise[:2]],
        },
        {
            "step": 3,
            "goal": "Advance to next lesson",
            "target": [n["lesson_id"] for n in next_topics[:2]],
        },
    ]

    ready_for_harder = bool(
        mastered_topics and not any(tp["status"] == "needs_revision" for tp in profile["topic_profiles"])
    )
    if ready_for_harder:
        readiness_reason = f"Student demonstrated mastery in {', '.join(sorted(mastered_topics))} with no topics needing revision."
    elif any(tp["status"] == "needs_revision" for tp in profile["topic_profiles"]):
        readiness_reason = "Revise weak topics before advancing to harder concepts."
    else:
        readiness_reason = "Complete more practice attempts to establish readiness for harder concepts."

    return {
        "learning_goal": learning_goal,
        "current_lesson": current_lesson,
        "concepts_to_revise": concepts_to_revise,
        "lessons_to_revisit": lessons_to_revisit,
        "recommended_practice": [
            {
                "topic": c["topic"],
                "difficulty": suggested_difficulty,
                "question_count": 5 if suggested_difficulty == "easy" else 3,
            }
            for c in concepts_to_revise
        ],
        "suggested_difficulty": suggested_difficulty,
        "ready_for_harder_concept": ready_for_harder,
        "readiness_reason": readiness_reason,
        "next_topics": next_topics,
        "checkpoints": checkpoints,
    }
