"""Phase 7 — Multimodal Educational Content Consistency Auditor."""

from __future__ import annotations

from typing import Any

from ai.quality_engine.multilingual_quality import evaluate_telugu_english_quality

_CONTRADICTION_PAIRS: tuple[tuple[str, str, str], ...] = (
    ("animal cell has cell wall", "animal cells only have a cell membrane", "Contradiction on animal cell wall."),
    ("sound travels in vacuum", "sound requires a medium", "Contradiction on sound medium requirement."),
    ("pressure = force * area", "pressure = force / area", "Contradiction on pressure formula."),
)


def audit_multimodal_curriculum_consistency(
    *,
    reference_outcome: dict[str, Any],
    lesson_package: dict[str, Any],
) -> dict[str, Any]:
    """Verify consistency across lesson, notes, Telugu/English, audio, diagram, lab, project, and quiz."""
    desc = str(reference_outcome.get("description") or "").lower()
    expected_concepts = [str(c).lower() for c in (reference_outcome.get("concepts") or []) if c]

    formats_checked: list[str] = []
    issues: list[dict[str, Any]] = []

    format_keys = (
        "original_lesson",
        "simplified_notes",
        "english_explanation",
        "telugu_explanation",
        "audio_script",
        "diagram_description",
        "interactive_activity",
        "virtual_lab",
        "project_guide",
        "assessment_question",
    )

    combined_texts: list[str] = []
    for fk in format_keys:
        val = lesson_package.get(fk)
        if not val:
            continue
        formats_checked.append(fk)
        text = str(val)
        lower = text.lower()
        combined_texts.append(lower)

        # Check Telugu quality specifically
        if fk == "telugu_explanation":
            te_eval = evaluate_telugu_english_quality(text, expected_language="te")
            if not te_eval["passed"]:
                issues.append({"format": fk, "issue": "telugu_quality_or_terminology_error", "details": te_eval["issues"]})

        # Check concept coverage against reference outcome
        if expected_concepts and not any(c in lower for c in expected_concepts):
            # Telugu explanation may use Telugu script terms, so only flag English-based formats if concept missing
            if fk != "telugu_explanation":
                issues.append(
                    {
                        "format": fk,
                        "issue": "missing_expected_concept_reference",
                        "expected_concepts": expected_concepts,
                    }
                )

    # Detect explicit scientific contradictions across formats
    all_blob = " ".join(combined_texts)
    for wrong_claim, _right_claim, msg in _CONTRADICTION_PAIRS:
        if wrong_claim in all_blob:
            issues.append({"format": "cross_format", "issue": "contradictory_explanation", "details": msg})

    # Check if reference outcome keywords appear in at least the core lesson
    if desc and lesson_package.get("original_lesson"):
        core_lower = str(lesson_package["original_lesson"]).lower()
        if expected_concepts and not any(c in core_lower for c in expected_concepts):
            issues.append({"format": "original_lesson", "issue": "missing_learning_objective"})

    return {
        "outcome_id": reference_outcome.get("outcome_id"),
        "consistent": len(issues) == 0,
        "formats_checked": formats_checked,
        "issues": issues,
        "reference_grounded": True,
    }
