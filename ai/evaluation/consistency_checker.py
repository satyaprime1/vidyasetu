"""Repeated-response consistency checker for VidyaSetu AI."""

from __future__ import annotations

import re
from typing import Any


def _tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[\w\u0C00-\u0C7F]+", (text or "").lower()) if len(t) >= 2}


def check_repeated_consistency(responses: list[dict[str, Any]]) -> dict[str, Any]:
    """Check whether repeated calls agree on language, source validity, and core terms."""

    if len(responses) < 2:
        return {"consistent": True, "overlap_ratio": 1.0, "samples": len(responses)}

    languages = {r.get("language") for r in responses}
    successes = {bool(r.get("success")) for r in responses}
    token_sets = [_tokens(str(r.get("response") or "")) for r in responses]

    base = token_sets[0]
    union_all = set().union(*token_sets)
    inter_all = base.intersection(*token_sets[1:]) if base else set()
    overlap_ratio = round(len(inter_all) / len(union_all), 2) if union_all else 0.0

    consistent = len(languages) == 1 and successes == {True} and overlap_ratio >= 0.4
    return {
        "consistent": consistent,
        "overlap_ratio": overlap_ratio,
        "languages_observed": sorted(str(l) for l in languages),
        "samples": len(responses),
    }
