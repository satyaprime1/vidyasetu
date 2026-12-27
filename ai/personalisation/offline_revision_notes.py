"""Offline structured revision-notes generator from downloaded Class 8 lessons."""

from __future__ import annotations

from typing import Any

from ai.response_validator import validate_revision_notes
from ai.terminology_manager import find_matching_terms


def generate_offline_revision_notes(
    lesson: dict[str, Any],
    *,
    language: str = "te",
) -> dict[str, Any]:
    """Build validated structured revision notes from a downloaded lesson dictionary."""

    if not isinstance(lesson, dict) or not lesson.get("title"):
        raise ValueError("Valid lesson dictionary with 'title' is required.")

    lang = (language or "te").strip().lower()
    title_en = str(lesson.get("title") or "").strip()
    title_te = str(lesson.get("title_te") or title_en).strip()
    summary = str(lesson.get("summary") or f"Revision notes for {title_en}.").strip()
    subject = str(lesson.get("subject") or "").strip() or None

    sections = lesson.get("content", {}).get("sections", []) if isinstance(lesson.get("content"), dict) else []
    key_concepts: list[str] = []
    important_points: list[str] = []

    for sec in sections:
        if not isinstance(sec, dict):
            continue
        h_te = str(sec.get("heading_te") or "").strip()
        h_en = str(sec.get("heading_en") or "").strip()
        b_te = str(sec.get("body_te") or "").strip()
        b_en = str(sec.get("body_en") or "").strip()

        if lang == "en":
            if h_en or h_te:
                key_concepts.append(h_en or h_te)
            if b_en or b_te:
                important_points.append(b_en or b_te)
        elif lang == "bilingual":
            if h_te or h_en:
                key_concepts.append(f"{h_te} ({h_en})".strip())
            if b_te or b_en:
                important_points.append(f"{b_te} | {b_en}".strip(" |"))
        else:
            if h_te or h_en:
                key_concepts.append(h_te or h_en)
            if b_te or b_en:
                important_points.append(b_te or b_en)

    if not key_concepts:
        key_concepts = [title_te if lang == "te" else title_en]
    if not important_points:
        important_points = [summary]

    matched_terms = find_matching_terms(f"{title_en} {summary}", subject=subject)
    important_definitions = [
        f"{t['en']} ({t['te']}): {t['note']}"
        for t in matched_terms[:5]
        if t.get("note")
    ]
    if not important_definitions:
        important_definitions = [f"{title_en}: {summary}"]

    quick_tip = (
        f"పునశ్చరణ సూచన: {title_te} లోని ముఖ్య నిర్వచనాలు మరియు ఉదాహరణలను ఒకసారి చదవండి."
        if lang == "te"
        else f"Quick tip: Review the {len(key_concepts)} core concepts and practice the lesson quiz."
    )

    payload = {
        "lesson_id": lesson.get("id"),
        "language": lang,
        "source": "local_content",
        "is_generative": False,
        "chapter_summary": summary,
        "important_definitions": important_definitions,
        "key_concepts": key_concepts,
        "important_points": important_points,
        "quick_revision": quick_tip,
    }
    validate_revision_notes(payload)
    return payload
