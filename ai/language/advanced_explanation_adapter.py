"""Adapts explanations into simple Telugu, simple English, bilingual, step-by-step, or example styles."""

from __future__ import annotations

from typing import Any

from ai.assistant import VidyaSetuAssistant
from ai.terminology_manager import format_terminology_hint

EXPLANATION_STYLES = {
    "simple_te": ("te", "explanation", "Use very simple Telugu for Class 8 students."),
    "simple_en": ("en", "explanation", "Use very simple English for Class 8 students."),
    "bilingual": ("bilingual", "explanation", "Give a clear Telugu explanation followed by English."),
    "step_by_step": ("auto", "step_by_step", "Break the explanation into clear numbered steps."),
    "example_based": ("auto", "real_life_example", "Explain primarily through relatable everyday examples."),
}


def adapt_explanation_style(
    assistant: VidyaSetuAssistant,
    *,
    question: str,
    style: str = "simple_te",
    preferred_language: str | None = None,
    subject: str | None = None,
    lesson_id: str | None = None,
    lesson_content: str | None = None,
    is_online: bool = True,
    downloaded_lessons: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Adapt an explanation to the requested style while preserving technical terms."""

    default_lang, mode, style_note = EXPLANATION_STYLES.get(
        style, EXPLANATION_STYLES["simple_te"]
    )
    chosen_lang = preferred_language or default_lang
    if style in {"simple_te", "simple_en", "bilingual"} and preferred_language is None:
        chosen_lang = default_lang

    term_hint = format_terminology_hint(question, subject=subject)
    extra = style_note if not term_hint else f"{style_note}\n{term_hint}"

    resp = assistant.ask(
        question=question,
        language=chosen_lang,
        response_type=mode,
        lesson_content=lesson_content,
        extra_context=extra,
        is_online=is_online,
        downloaded_lessons=downloaded_lessons,
        subject=subject,
        lesson_id=lesson_id,
    ).to_dict()

    resp["explanation_style"] = style if style in EXPLANATION_STYLES else "simple_te"
    return resp
