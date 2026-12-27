"""Telugu and English educational quality, terminology, and numeric validation."""

from __future__ import annotations

import re
from typing import Any

_TELUGU_RE = re.compile(r"[\u0c00-\u0c7f]")
_ENGLISH_RE = re.compile(r"[a-zA-Z]{2,}")

CURATED_TELUGU_SCIENCE_TERMS: dict[str, str] = {
    "electric current": "విద్యుత్ ప్రవాహం",
    "electric charge": "విద్యుత్ ఆవేశం",
    "voltage": "వోల్టేజ్",
    "resistance": "నిరోధం",
    "photosynthesis": "కిరణజన్య సంయోగక్రియ",
    "friction": "ఘర్షణ",
    "force": "బలం",
    "pressure": "పీడనం",
}


def evaluate_telugu_english_quality(
    text: str,
    *,
    expected_language: str = "te",
    expected_terms: list[str] | None = None,
    source_numbers: list[str] | None = None,
) -> dict[str, Any]:
    """Validate script, terminology, and numeric preservation in Telugu/English outputs."""
    content = (text or "").strip()
    if not content:
        return {
            "passed": False,
            "quality_score": 0.0,
            "issues": ["Empty response text."],
        }

    has_te = bool(_TELUGU_RE.search(content))
    has_en = bool(_ENGLISH_RE.search(content))
    issues: list[str] = []

    lang = expected_language.lower()
    if lang == "te" and not has_te:
        issues.append("Expected Telugu script characters are missing.")
    elif lang == "en" and not has_en:
        issues.append("Expected English text is missing.")
    elif lang == "bilingual" and not (has_te and has_en):
        issues.append("Bilingual output must include both Telugu and English.")

    # Terminology preservation check
    terms = expected_terms or []
    missing_terms = [t for t in terms if t.lower() not in content.lower()]
    if missing_terms:
        issues.append(f"Missing expected terminology: {', '.join(missing_terms)}.")

    # Numeric consistency check (e.g., 20 N, 4 m^2, 5 Pa preserved in translation)
    nums = source_numbers or []
    missing_nums = [n for n in nums if n not in content]
    if missing_nums:
        issues.append(f"Numeric values altered or dropped: {', '.join(missing_nums)}.")

    checks_total = 1 + (1 if terms else 0) + (1 if nums else 0)
    checks_passed = checks_total - len(issues)
    score = round(max(0.0, checks_passed / max(1, checks_total)), 3)

    return {
        "expected_language": lang,
        "has_telugu_script": has_te,
        "has_english_text": has_en,
        "missing_terms": missing_terms,
        "missing_numbers": missing_nums,
        "quality_score": score,
        "passed": len(issues) == 0,
        "issues": issues,
    }
