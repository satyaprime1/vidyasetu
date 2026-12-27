"""Intelligent lesson transformation & accessible layered explanations."""

from __future__ import annotations

import re
from typing import Any

from ai.quality_engine.multilingual_quality import CURATED_TELUGU_SCIENCE_TERMS
from ai.shared import sanitize_untrusted_lesson_text


def transform_lesson(
    *,
    lesson_id: str,
    title: str,
    content: str,
    section_id: str | None = None,
    page_ref: str | None = None,
    language: str = "en",
) -> dict[str, Any]:
    """Transform supplied lesson text into grounded, accessible learning formats."""
    safe_text = sanitize_untrusted_lesson_text(content)
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", safe_text) if s.strip()]

    if not sentences:
        return {
            "ok": False,
            "lesson_id": lesson_id,
            "error": "Lesson content is empty after sanitization.",
        }

    # Extract grounded terminology from curated Telugu-English glossary
    lower_text = safe_text.lower()
    terminology: list[dict[str, str]] = []
    for en_term, te_term in CURATED_TELUGU_SCIENCE_TERMS.items():
        if en_term in lower_text:
            terminology.append({"term_en": en_term.title(), "term_te": te_term})

    simplified = sentences[0]
    summary = " ".join(sentences[: min(2, len(sentences))])
    study_notes = [f"- {s}" for s in sentences[:5]]
    step_by_step = [f"Step {idx + 1}: {s}" for idx, s in enumerate(sentences[:4])]

    # Extract real-world example sentences only if present in source text
    examples = [
        s for s in sentences
        if any(kw in s.lower() for kw in ("example", "such as", "used in", "torch", "lamp", "daily"))
    ]

    if terminology and language.lower() in ("te", "bilingual"):
        te_terms_str = ", ".join(f"{t['term_en']} ({t['term_te']})" for t in terminology)
        bilingual = f"{summary} | ముఖ్య పదాలు: {te_terms_str}"
    else:
        bilingual = summary

    return {
        "ok": True,
        "lesson_reference": {
            "lesson_id": lesson_id,
            "title": title,
            "section_id": section_id,
            "page_ref": page_ref,
        },
        "simplified_explanation": simplified,
        "detailed_explanation": safe_text,
        "structured_study_notes": study_notes,
        "step_by_step_guide": step_by_step,
        "real_world_examples": examples,
        "key_terminology": terminology,
        "bilingual_explanation": bilingual,
        "chapter_summary": summary,
        "accessibility": {
            "plain_language_summary": simplified,
            "layered_levels": ["simplified", "structured_notes", "detailed"],
            "short_sections_count": len(study_notes),
        },
        "source": "local_lesson_transformer",
    }
