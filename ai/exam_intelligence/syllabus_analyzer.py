"""Syllabus structure extraction and Knowledge Graph prerequisite mapping."""

from __future__ import annotations

from typing import Any

from ai.cognitive_engine.concept_graph import ConceptGraph, build_class8_curriculum_graph

DEFAULT_CLASS8_SCIENCE_SYLLABUS: tuple[dict[str, Any], ...] = (
    {
        "chapter": "Electricity",
        "lesson_id": "PHY_ELEC",
        "topics": [
            {"topic": "Electric Charge", "difficulty": "easy"},
            {"topic": "Electric Current", "difficulty": "medium"},
            {"topic": "Voltage", "difficulty": "medium"},
            {"topic": "Resistance", "difficulty": "hard"},
        ],
    },
    {
        "chapter": "Force and Friction",
        "lesson_id": "PHY_FORCE",
        "topics": [
            {"topic": "Force and Pressure", "difficulty": "medium"},
            {"topic": "Friction", "difficulty": "medium"},
        ],
    },
    {
        "chapter": "Light and Sound",
        "lesson_id": "PHY_OPT_SND",
        "topics": [
            {"topic": "Sound", "difficulty": "easy"},
            {"topic": "Reflection of Light", "difficulty": "medium"},
        ],
    },
    {
        "chapter": "Cell and Plant Biology",
        "lesson_id": "BIO_CELL",
        "topics": [
            {"topic": "Cell Structure", "difficulty": "easy"},
            {"topic": "Photosynthesis", "difficulty": "easy"},
        ],
    },
)


def analyze_syllabus(
    syllabus: list[dict[str, Any]] | None = None,
    *,
    subject: str = "Science",
    graph: ConceptGraph | None = None,
) -> dict[str, Any]:
    """Normalize chapters, topics, lesson mappings, and Knowledge Graph prerequisites."""
    active_graph = graph or build_class8_curriculum_graph()
    raw_chapters = syllabus if syllabus is not None else list(DEFAULT_CLASS8_SCIENCE_SYLLABUS)

    chapters: list[dict[str, Any]] = []
    flat_topics: list[dict[str, Any]] = []
    seen_topics: set[str] = set()

    for ch in raw_chapters:
        chapter_name = str(ch.get("chapter") or ch.get("title") or "General").strip()
        lesson_id = ch.get("lesson_id")
        topic_entries: list[dict[str, Any]] = []

        for raw_t in ch.get("topics", []):
            if isinstance(raw_t, str):
                t_name = raw_t.strip()
                diff = "medium"
            else:
                t_name = str(raw_t.get("topic") or raw_t.get("name") or "").strip()
                diff = str(raw_t.get("difficulty") or "medium").lower()
            if not t_name:
                continue
            norm = t_name.lower()
            if norm in seen_topics:
                continue
            seen_topics.add(norm)

            prereqs = active_graph.get_prerequisites(t_name) if t_name in active_graph.nodes else []
            entry = {
                "topic": t_name,
                "chapter": chapter_name,
                "lesson_id": lesson_id,
                "difficulty": diff,
                "prerequisites": prereqs,
            }
            topic_entries.append(entry)
            flat_topics.append(entry)

        if topic_entries:
            chapters.append({
                "chapter": chapter_name,
                "lesson_id": lesson_id,
                "topic_count": len(topic_entries),
                "topics": topic_entries,
            })

    return {
        "subject": subject,
        "chapter_count": len(chapters),
        "total_topics": len(flat_topics),
        "chapters": chapters,
        "topics": flat_topics,
    }
