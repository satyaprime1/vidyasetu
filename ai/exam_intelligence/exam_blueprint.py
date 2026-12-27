"""Configurable exam blueprint generator (explicitly labelled when non-official)."""

from __future__ import annotations

from typing import Any

COGNITIVE_CATEGORIES = (
    "Remembering",
    "Understanding",
    "Applying",
    "Analysing",
    "Problem-solving",
)


def generate_exam_blueprint(
    syllabus_data: dict[str, Any],
    *,
    total_questions: int = 8,
    marks_per_question: int = 1,
    duration_minutes: int = 20,
    difficulty_distribution: dict[str, float] | None = None,
    official_blueprint: bool = False,
) -> dict[str, Any]:
    """Generate a chapter-balanced examination blueprint."""
    chapters = syllabus_data.get("chapters", [])
    q_count = max(1, int(total_questions))
    diff_dist = difficulty_distribution or {"easy": 0.35, "medium": 0.45, "hard": 0.20}

    chapter_allocations: list[dict[str, Any]] = []
    if chapters:
        base_per_ch = q_count // len(chapters)
        remainder = q_count % len(chapters)
        for idx, ch in enumerate(chapters):
            alloc = base_per_ch + (1 if idx < remainder else 0)
            if alloc > 0:
                chapter_allocations.append({
                    "chapter": ch["chapter"],
                    "question_count": alloc,
                    "topics": [t["topic"] for t in ch.get("topics", [])],
                })

    # Distribute cognitive categories proportionally
    cat_counts = {}
    base_cat = q_count // len(COGNITIVE_CATEGORIES)
    rem_cat = q_count % len(COGNITIVE_CATEGORIES)
    for idx, cat in enumerate(COGNITIVE_CATEGORIES):
        cat_counts[cat] = base_cat + (1 if idx < rem_cat else 0)

    return {
        "subject": syllabus_data.get("subject", "Science"),
        "blueprint_type": "official_pattern" if official_blueprint else "suggested_practice_format",
        "total_questions": q_count,
        "marks_per_question": marks_per_question,
        "total_marks": q_count * marks_per_question,
        "duration_minutes": duration_minutes,
        "difficulty_distribution": diff_dist,
        "cognitive_category_distribution": cat_counts,
        "chapter_allocations": chapter_allocations,
        "note": (
            "Official curriculum blueprint."
            if official_blueprint
            else "Suggested practice format only; not an official board examination pattern."
        ),
    }
