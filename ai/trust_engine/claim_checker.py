"""Unsupported-claim detection against retrieved educational evidence."""

from __future__ import annotations

import re
from typing import Any

from ai.shared import sanitize_untrusted_lesson_text


def detect_unsupported_claims(
    response_text: str,
    reference_texts: list[str] | None = None,
) -> dict[str, Any]:
    """Identify numeric or factual claims in response_text absent from reference_texts."""
    refs_joined = " ".join(
        sanitize_untrusted_lesson_text(str(t)) for t in (reference_texts or [])
    ).lower()
    sentences = [s.strip() for s in re.split(r"[.!?]+", response_text or "") if s.strip()]

    if not sentences:
        return {
            "unsupported_claims": [],
            "claim_support_ratio": 1.0,
            "has_unsupported_claims": False,
        }

    if not refs_joined.strip():
        return {
            "unsupported_claims": sentences,
            "claim_support_ratio": 0.0,
            "has_unsupported_claims": True,
        }

    unsupported: list[str] = []
    for sent in sentences:
        # Check numeric claims first (most common hallucination vector in science/math)
        nums = re.findall(r"\b\d+(?:\.\d+)?\b", sent)
        if nums and any(n not in refs_joined for n in nums):
            unsupported.append(sent)
            continue

        # Check content keywords overlap
        words = [w for w in re.findall(r"[a-zA-Z]{5,}", sent.lower())]
        if words:
            hits = sum(1 for w in words if w in refs_joined)
            if (hits / len(words)) < 0.30:
                unsupported.append(sent)

    supported_count = len(sentences) - len(unsupported)
    ratio = round(supported_count / len(sentences), 3)
    return {
        "unsupported_claims": unsupported,
        "claim_support_ratio": ratio,
        "has_unsupported_claims": len(unsupported) > 0,
    }
