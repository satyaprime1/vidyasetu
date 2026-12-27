"""Shared tokenization, prompt-injection sanitization, PII redaction, and prompt versions."""

from __future__ import annotations

import re

ENGLISH_STOPWORDS: frozenset[str] = frozenset({
    "the", "is", "are", "was", "were", "a", "an", "of", "in", "to", "for",
    "and", "or", "with", "that", "this", "it", "as", "by", "from", "on", "at",
})

PROMPT_VERSIONS: dict[str, str] = {
    "tutor_explanation": "v2.1",
    "practice_questions": "v2.0",
    "revision_notes": "v2.0",
    "subjective_evaluation": "v1.2",
    "project_mentoring": "v1.1",
}

_INJECTION_LINE_RE = re.compile(
    r"(?im)^.*?\b(ignore\s+(all\s+)?previous\s+instructions|system\s*prompt|override\s+rules|act\s+as\s+admin).*?$"
)
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"\b(?:\+?\d{1,3}[-.\s]?)?\d{10}\b")


def extract_content_tokens(text: str, *, min_len: int = 4) -> set[str]:
    """Extract lowercase content tokens excluding common stopwords."""
    return {
        tok
        for tok in re.findall(r"[a-zA-Z0-9_]+", (text or "").lower())
        if len(tok) >= min_len and tok not in ENGLISH_STOPWORDS
    }


def sanitize_untrusted_lesson_text(text: str) -> str:
    """Strip embedded prompt-injection directives from uploaded educational documents."""
    if not isinstance(text, str):
        return ""
    cleaned = _INJECTION_LINE_RE.sub("", text)
    return re.sub(r"\n{3,}", "\n\n", cleaned).strip()


def redact_sensitive_info(text: str) -> str:
    """Mask email addresses and phone numbers before logging."""
    if not isinstance(text, str):
        return ""
    masked = _EMAIL_RE.sub("[REDACTED_EMAIL]", text)
    return _PHONE_RE.sub("[REDACTED_PHONE]", masked)
