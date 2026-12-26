"""Bilingual Telugu/English detection, validation, and language-consistency helpers."""

from __future__ import annotations

import re
from dataclasses import dataclass

SUPPORTED_LANGUAGES: dict[str, str] = {
    "te": (
        "Respond in simple, natural Telugu suitable for a Class 8 student. "
        "Keep scientific and mathematical symbols/terms accurate (with English terms in parentheses where helpful)."
    ),
    "en": (
        "Respond in simple, clear English suitable for a Class 8 student, "
        "preserving mathematical notation and scientific terminology accurately."
    ),
    "bilingual": (
        "Respond with a clear Telugu explanation first, followed by a concise "
        "English summary for a Class 8 student. Preserve math and science terms accurately."
    ),
}

_TELUGU_CHAR_RE = re.compile(r"[\u0C00-\u0C7F]")
_LATIN_CHAR_RE = re.compile(r"[A-Za-z]")


@dataclass(frozen=True)
class LanguageResolution:
    """Result of resolving explicit vs auto-detected student language."""

    output_language: str
    detected_input_language: str  # "te" | "en" | "mixed" | "unknown"
    is_mixed_input: bool
    language_mismatch: bool


def detect_language(text: str) -> str:
    """Detect whether text is Telugu, English, mixed, or unknown."""

    if not text or not text.strip():
        return "unknown"

    te_count = len(_TELUGU_CHAR_RE.findall(text))
    en_count = len(_LATIN_CHAR_RE.findall(text))

    if te_count > 0 and en_count > 0:
        # If both scripts appear significantly, mark as mixed
        total = te_count + en_count
        if te_count / total >= 0.2 and en_count / total >= 0.2:
            return "mixed"
        return "te" if te_count >= en_count else "en"
    if te_count > 0:
        return "te"
    if en_count > 0:
        return "en"
    return "unknown"


def resolve_language(question: str, preferred_language: str | None = "te") -> LanguageResolution:
    """Resolve output language and flag mixed-script or mismatched input."""

    detected = detect_language(question)
    is_mixed = detected == "mixed"
    raw_pref = (preferred_language or "auto").strip().lower()

    if raw_pref == "auto":
        if detected == "te":
            chosen = "te"
        elif detected == "mixed":
            chosen = "bilingual"
        else:
            chosen = "en"
        return LanguageResolution(
            output_language=chosen,
            detected_input_language=detected,
            is_mixed_input=is_mixed,
            language_mismatch=False,
        )

    if raw_pref not in SUPPORTED_LANGUAGES:
        allowed = ", ".join(sorted(SUPPORTED_LANGUAGES.keys()))
        raise ValueError(f"Unsupported language '{preferred_language}'. Expected one of: {allowed}, auto.")

    mismatch = (
        raw_pref in {"te", "en"}
        and detected in {"te", "en"}
        and raw_pref != detected
    )
    return LanguageResolution(
        output_language=raw_pref,
        detected_input_language=detected,
        is_mixed_input=is_mixed,
        language_mismatch=mismatch,
    )
