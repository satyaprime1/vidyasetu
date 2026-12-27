"""Educational terminology manager for accurate Telugu/English scientific & math terms."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

DEFAULT_TERMS_PATH = Path(__file__).resolve().parent.parent / "data" / "educational_terms.json"


@lru_cache(maxsize=4)
def _load_terms_cached(path_str: str) -> tuple[dict[str, Any], ...]:
    target = Path(path_str)
    if not target.exists():
        return ()
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
        terms = data.get("terms", []) if isinstance(data, dict) else []
        return tuple(t for t in terms if isinstance(t, dict))
    except (OSError, json.JSONDecodeError):
        return ()


def load_educational_terms(path: Path | str | None = None) -> list[dict[str, Any]]:
    """Load curated Telugu/English educational terms from JSON (cached per path)."""

    target = Path(path) if path is not None else DEFAULT_TERMS_PATH
    return list(_load_terms_cached(str(target.resolve())))


def find_matching_terms(
    text: str,
    *,
    subject: str | None = None,
    terms: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Find terminology entries mentioned in text (in English or Telugu)."""

    clean = (text or "").strip().lower()
    if not clean:
        return []

    pool = terms if terms is not None else load_educational_terms()
    subj_filter = (subject or "").strip().lower()
    matches: list[dict[str, Any]] = []

    for item in pool:
        if subj_filter and str(item.get("subject") or "").strip().lower() != subj_filter:
            continue
        en_term = str(item.get("en") or "").strip().lower()
        te_term = str(item.get("te") or "").strip().lower()
        if (en_term and en_term in clean) or (te_term and te_term in clean):
            matches.append(item)

    return matches


def format_terminology_hint(
    text: str,
    *,
    subject: str | None = None,
    terms: list[dict[str, Any]] | None = None,
) -> str | None:
    """Format a compact terminology preservation hint for prompt injection."""

    matches = find_matching_terms(text, subject=subject, terms=terms)
    if not matches:
        return None

    lines: list[str] = []
    for item in matches[:5]:
        en = item.get("en", "")
        te = item.get("te", "")
        symbol = item.get("symbol")
        line = f"- {en} = {te}"
        if symbol:
            line += f" (Formula/Symbol: {symbol})"
        lines.append(line)
    return "Key Terminology (preserve accurately):\n" + "\n".join(lines)
