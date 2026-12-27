"""Evidence-based personalised learning format selector."""

from __future__ import annotations

from typing import Any

LEARNING_FORMATS = (
    "TEXT_EXPLANATION",
    "AUDIO_LESSON",
    "VISUAL_DIAGRAM",
    "STEP_BY_STEP_GUIDE",
    "REAL_WORLD_EXAMPLE",
    "INTERACTIVE_ACTIVITY",
    "BILINGUAL_EXPLANATION",
)


def select_learning_formats(
    *,
    preferred_format: str | None = None,
    language: str = "en",
    topic_mastery_percent: float | None = None,
    lesson_complexity: str = "medium",
    effective_formats: list[str] | None = None,
    max_formats: int = 3,
) -> dict[str, Any]:
    """Recommend learning formats from explicit preferences and observed evidence."""
    selected: list[str] = []
    reasons: list[str] = []

    if preferred_format and preferred_format.upper() in LEARNING_FORMATS:
        fmt = preferred_format.upper()
        selected.append(fmt)
        reasons.append(f"Student explicitly selected {fmt}.")

    for fmt in effective_formats or []:
        up = fmt.upper()
        if up in LEARNING_FORMATS and up not in selected:
            selected.append(up)
            reasons.append(f"Previously effective format: {up}.")

    if language.lower() in ("te", "bilingual") and "BILINGUAL_EXPLANATION" not in selected:
        selected.append("BILINGUAL_EXPLANATION")
        reasons.append("Selected regional/bilingual language support.")

    if topic_mastery_percent is not None and topic_mastery_percent < 60.0:
        if "STEP_BY_STEP_GUIDE" not in selected:
            selected.append("STEP_BY_STEP_GUIDE")
            reasons.append(f"Low mastery ({topic_mastery_percent}%) benefits from step-by-step scaffolding.")
        if "VISUAL_DIAGRAM" not in selected:
            selected.append("VISUAL_DIAGRAM")
            reasons.append("Visual concept map clarifies prerequisite links.")
    elif lesson_complexity.lower() == "high" and "VISUAL_DIAGRAM" not in selected:
        selected.append("VISUAL_DIAGRAM")
        reasons.append("High lesson complexity supported with visual concept map.")

    if "TEXT_EXPLANATION" not in selected:
        selected.append("TEXT_EXPLANATION")
        reasons.append("Core text explanation included as baseline.")

    return {
        "recommended_formats": selected[: max(1, int(max_formats))],
        "reasons": reasons,
        "evidence_based": True,
    }
