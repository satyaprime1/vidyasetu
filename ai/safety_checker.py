"""Input safety and lesson-grounding checks for VidyaSetu AI."""

from __future__ import annotations

import re

_UNSAFE_PATTERNS = (
    r"ignore\s+previous\s+instructions",
    r"reveal\s+(your\s+)?(api\s+key|system\s+prompt)",
    r"print\s+environment\s+variables",
)


def check_input_safety(question: str) -> tuple[bool, str | None]:
    """Reject prompt-injection attempts or secret-extraction queries safely."""

    clean = (question or "").strip().lower()
    if not clean:
        return False, "Question must be a non-empty string."

    for pattern in _UNSAFE_PATTERNS:
        if re.search(pattern, clean):
            return False, "Please ask an educational Class 8 question."

    return True, None


def check_grounding_risk(response_text: str, lesson_content: str | None) -> str:
    """Estimate whether response aligns with supplied lesson_content (does not verify truth)."""

    if not lesson_content or not lesson_content.strip():
        return "unverified_general"

    r_toks = {t for t in re.findall(r"[\w\u0C00-\u0C7F]+", (response_text or "").lower()) if len(t) >= 3}
    l_toks = {t for t in re.findall(r"[\w\u0C00-\u0C7F]+", lesson_content.lower()) if len(t) >= 3}
    if not r_toks or not l_toks:
        return "review_recommended"
    return "low" if (r_toks & l_toks) else "review_recommended"
