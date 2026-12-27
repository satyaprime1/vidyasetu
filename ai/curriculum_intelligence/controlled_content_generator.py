"""Phase 10 — Curriculum-Aware Controlled Content Generation."""

from __future__ import annotations

from typing import Any

from ai.cognitive_engine.concept_graph import ConceptGraph, build_class8_curriculum_graph
from ai.quality_engine.multilingual_quality import CURATED_TELUGU_SCIENCE_TERMS

SUPPORTED_DRAFT_TYPES = (
    "lesson_outline",
    "concept_explanation",
    "example",
    "practice_question",
    "practical_activity",
    "telugu_explanation",
)


def generate_controlled_curriculum_draft(
    *,
    outcome: dict[str, Any],
    draft_type: str,
    verified_lesson_context: str | None = None,
    graph: ConceptGraph | None = None,
) -> dict[str, Any]:
    """Draft missing educational material grounded in verified curriculum outcomes."""
    dtype = draft_type.strip().lower()
    if dtype not in SUPPORTED_DRAFT_TYPES:
        raise ValueError(f"Unsupported draft_type '{draft_type}'.")

    desc = str(outcome.get("description") or "").strip()
    if not desc:
        raise ValueError("outcome must contain a non-empty description.")

    cg = graph or build_class8_curriculum_graph()
    concepts = [str(c) for c in (outcome.get("concepts") or []) if c]
    primary = concepts[0] if concepts else str(outcome.get("chapter") or "Core Concept")

    prereqs: list[str] = []
    for c in concepts:
        if c in cg.nodes:
            for pre in cg.get_prerequisites(c):
                if pre not in prereqs:
                    prereqs.append(pre)

    if dtype == "lesson_outline":
        content = {
            "title": f"{primary} — Lesson Outline",
            "prerequisites": prereqs,
            "sections": [
                f"1. Prerequisite Recap: {', '.join(prereqs) if prereqs else 'Foundational terms'}",
                f"2. Core Concept: {desc}",
                "3. Real-World Example & Guided Check",
            ],
        }
    elif dtype == "concept_explanation":
        base = verified_lesson_context.strip() if verified_lesson_context else desc
        content = {
            "explanation": f"{primary}: {base}",
            "prerequisite_note": f"Builds on: {', '.join(prereqs)}." if prereqs else None,
        }
    elif dtype == "example":
        content = {
            "example": f"Real-world application of {primary}: relate it directly to '{desc}'.",
        }
    elif dtype == "practice_question":
        cog = str(outcome.get("expected_cognitive_level") or "Applying")
        content = {
            "question": f"Apply {primary} to explain: {desc}",
            "expected_cognitive_level": cog,
            "concepts": concepts or [primary],
        }
    elif dtype == "practical_activity":
        content = {
            "activity_title": f"Hands-on / Virtual Investigation: {primary}",
            "objective": desc,
            "steps": [
                "Predict what happens when key variables change.",
                "Observe and record measurements.",
                "Compare observations with the stated learning outcome.",
            ],
        }
    else:  # telugu_explanation
        te_term = CURATED_TELUGU_SCIENCE_TERMS.get(primary.lower(), primary)
        content = {
            "telugu_explanation": f"{te_term} ({primary}): {desc}",
            "verified_telugu_term": te_term,
        }

    # Source validation check
    unsupported_flags: list[str] = []
    if not verified_lesson_context and dtype in {"concept_explanation", "example"}:
        unsupported_flags.append("No verified_lesson_context supplied; draft is grounded only in outcome description.")

    return {
        "ok": True,
        "outcome_id": outcome.get("outcome_id"),
        "draft_type": dtype,
        "prerequisites_respected": prereqs,
        "content": content,
        "source_ref": outcome.get("source_ref"),
        "unsupported_flags": unsupported_flags,
        "requires_human_review": True,
        "officially_approved": False,
        "offline_mode": True,
        "gemini_called": False,
    }
