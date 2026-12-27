"""Evidence verification and fabricated-reference rejection for AI responses."""

from __future__ import annotations

import re
from typing import Any

_STOPWORDS = {
    "the", "is", "are", "was", "were", "a", "an", "of", "in", "to", "for",
    "and", "or", "with", "that", "this", "it", "as", "by", "from", "on", "at",
}


def _content_tokens(text: str) -> set[str]:
    return {
        tok
        for tok in re.findall(r"[a-zA-Z0-9_]+", text.lower())
        if len(tok) >= 4 and tok not in _STOPWORDS
    }


def verify_evidence_grounding(
    response_text: str,
    lesson_sources: list[dict[str, Any]] | None = None,
    *,
    cited_references: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Verify lesson grounding, reject fabricated citations, and detect source conflicts."""
    sources = lesson_sources or []
    valid_lesson_ids = {
        str(s.get("lesson_id") or "").strip().lower()
        for s in sources
        if s.get("lesson_id")
    }
    valid_sections = {
        str(s.get("section_id") or "").strip().lower()
        for s in sources
        if s.get("section_id")
    }

    fabricated_refs: list[dict[str, Any]] = []
    verified_refs: list[dict[str, Any]] = []
    for ref in cited_references or []:
        lid = str(ref.get("lesson_id") or "").strip().lower()
        sid = str(ref.get("section_id") or "").strip().lower()
        if (lid and lid not in valid_lesson_ids) or (sid and sid not in valid_sections):
            fabricated_refs.append(ref)
        else:
            verified_refs.append(ref)

    if not sources:
        return {
            "grounding_status": "insufficient_evidence",
            "source_classification": "general_educational_knowledge",
            "grounding_score": 0.0,
            "fabricated_references": fabricated_refs,
            "verified_references": verified_refs,
            "matched_sources": [],
            "conflicting_sources": False,
        }

    resp_tokens = _content_tokens(response_text)
    matched_sources: list[dict[str, Any]] = []
    best_overlap = 0.0

    for src in sources:
        src_text = f"{src.get('title', '')} {src.get('content', '')}"
        src_tokens = _content_tokens(src_text)
        if not resp_tokens or not src_tokens:
            overlap = 0.0
        else:
            overlap = len(resp_tokens & src_tokens) / max(1, min(len(resp_tokens), 12))
        if overlap >= 0.25:
            matched_sources.append({
                "lesson_id": src.get("lesson_id"),
                "section_id": src.get("section_id"),
                "overlap_score": round(min(1.0, overlap), 3),
            })
        best_overlap = max(best_overlap, min(1.0, overlap))

    # Detect simple numeric/polarity conflicts across retrieved sources
    src_numbers = [set(re.findall(r"\b\d+(?:\.\d+)?\b", str(s.get("content", "")))) for s in sources]
    conflicting = False
    if len(sources) >= 2:
        has_not = [bool(re.search(r"\b(not|never|cannot)\b", str(s.get("content", "")).lower())) for s in sources]
        if any(has_not) and not all(has_not) and matched_sources:
            conflicting = True
        elif all(src_numbers) and len(set().union(*src_numbers)) > max(len(n) for n in src_numbers) and len(matched_sources) >= 2:
            # Distinct numeric values across matched sources on same query
            conflicting = True

    if fabricated_refs:
        status = "fabricated_reference_detected"
    elif conflicting:
        status = "conflicting_sources"
    elif best_overlap >= 0.30:
        status = "lesson_grounded"
    else:
        status = "ungrounded_or_unrelated"

    classification = (
        "lesson_grounded" if status == "lesson_grounded" else "general_educational_knowledge"
    )

    return {
        "grounding_status": status,
        "source_classification": classification,
        "grounding_score": round(best_overlap, 3),
        "fabricated_references": fabricated_refs,
        "verified_references": verified_refs,
        "matched_sources": matched_sources,
        "conflicting_sources": conflicting,
    }
