"""Feature 1A — Deterministic Cognitive Load & Explanation Complexity Analyzer."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Any

# Curated technical/scientific terms across Class 6-10 Science & Math for deterministic offline detection
_TECHNICAL_TERMS: frozenset[str] = frozenset(
    {
        "ampere",
        "amperage",
        "anode",
        "cathode",
        "capacitance",
        "charge",
        "circuit",
        "conductance",
        "conductor",
        "coulomb",
        "current",
        "dielectric",
        "drift",
        "electrolysis",
        "electrolyte",
        "electromagnet",
        "electromagnetic",
        "electromotive",
        "electron",
        "electrostatic",
        "emf",
        "filament",
        "flux",
        "frequency",
        "galvanometer",
        "impedance",
        "inductance",
        "insulator",
        "ion",
        "ionization",
        "joule",
        "kirchhoff",
        "magnetic",
        "magnetism",
        "ohm",
        "ohmic",
        "parallel",
        "potential",
        "proton",
        "quantum",
        "reactance",
        "rectifier",
        "resistance",
        "resistivity",
        "resistor",
        "rheostat",
        "semiconductor",
        "series",
        "solenoid",
        "superconductor",
        "terminal",
        "thermionic",
        "transformer",
        "transistor",
        "valence",
        "volt",
        "voltage",
        "watt",
        "wavelength",
    }
)

_ABSTRACT_CONCEPTS: frozenset[str] = frozenset(
    {
        "potential difference",
        "electric field",
        "electromotive force",
        "electron drift",
        "resistivity",
        "impedance",
        "capacitance",
        "inductance",
        "quantum",
        "ionization",
        "electrostatic potential",
        "magnetic flux",
    }
)

_CONCRETE_ANCHOR_MARKERS: tuple[str, ...] = (
    "for example",
    "such as",
    "like a",
    "imagine",
    "consider a",
    "torch",
    "battery",
    "bulb",
    "water pipe",
    "tap",
    "switch",
    "wire",
)


@dataclass(frozen=True)
class CognitiveLoadRules:
    """Transparent, configurable thresholds for evaluating material cognitive load."""

    grade_level: int = 8
    max_avg_sentence_words: float = 18.0
    max_terminology_density_per_100_words: float = 12.0
    max_concepts_per_100_words: float = 6.5
    max_section_words: int = 180
    max_abstract_without_anchor: int = 1


def get_grade_cognitive_rules(grade: str | int | None = None) -> CognitiveLoadRules:
    """Return transparent grade-calibrated rules (assesses material, not student ability)."""
    grade_num = 8
    if isinstance(grade, int):
        grade_num = max(5, min(12, grade))
    elif isinstance(grade, str):
        m = re.search(r"\d+", grade)
        if m:
            grade_num = max(5, min(12, int(m.group(0))))

    if grade_num <= 6:
        return CognitiveLoadRules(
            grade_level=grade_num,
            max_avg_sentence_words=14.0,
            max_terminology_density_per_100_words=8.0,
            max_concepts_per_100_words=5.0,
            max_section_words=140,
            max_abstract_without_anchor=0,
        )
    if grade_num <= 8:
        return CognitiveLoadRules(grade_level=grade_num)
    return CognitiveLoadRules(
        grade_level=grade_num,
        max_avg_sentence_words=22.0,
        max_terminology_density_per_100_words=15.0,
        max_concepts_per_100_words=8.0,
        max_section_words=240,
        max_abstract_without_anchor=2,
    )


def _split_sentences(text: str) -> list[str]:
    parts = [s.strip() for s in re.split(r"[.!?]+", text) if s.strip()]
    return parts


def _extract_words(text: str) -> list[str]:
    return re.findall(r"[A-Za-z][A-Za-z0-9'-]*", text)


def analyze_cognitive_load(
    text: str,
    *,
    concepts: list[str] | None = None,
    grade: str | int | None = None,
    rules: CognitiveLoadRules | None = None,
    source_ref: str | None = None,
) -> dict[str, Any]:
    """Analyse explanation complexity, terminology density, sentence complexity, and concept density."""
    cfg = rules or get_grade_cognitive_rules(grade)
    clean_text = (text or "").strip()
    if not clean_text:
        return {
            "ok": False,
            "error": "Explanation text is empty.",
            "assesses_material_only": True,
            "measures_student_ability": False,
            "source_ref": source_ref,
        }

    sentences = _split_sentences(clean_text)
    words = _extract_words(clean_text)
    word_count = len(words)
    sentence_count = max(1, len(sentences))
    avg_sentence_words = round(word_count / sentence_count, 2)

    long_sentences = [s for s in sentences if len(_extract_words(s)) > cfg.max_avg_sentence_words + 6]

    lower_words = [w.lower() for w in words]
    # Technical terms: curated lexicon + uppercase acronyms (>=2 chars) + long rare/scientific words (>=12 chars)
    tech_hits: list[str] = []
    for w, lw in zip(words, lower_words):
        if lw in _TECHNICAL_TERMS or (w.isupper() and len(w) >= 2) or len(lw) >= 13:
            tech_hits.append(lw)
    unique_tech_terms = sorted(set(tech_hits))
    terminology_density = round((len(tech_hits) / max(1, word_count)) * 100.0, 2)

    lower_blob = clean_text.lower()
    present_concepts: list[str] = []
    for c in concepts or []:
        if c and c.lower() in lower_blob:
            present_concepts.append(c)
    # Also count distinct technical concepts introduced if no explicit concept list supplied
    concept_count = len(set(present_concepts)) if concepts else len(unique_tech_terms)
    concept_density = round((concept_count / max(1, word_count)) * 100.0, 2)

    abstract_found = sorted(ac for ac in _ABSTRACT_CONCEPTS if ac in lower_blob)
    has_concrete_anchor = any(marker in lower_blob for marker in _CONCRETE_ANCHOR_MARKERS)
    unanchored_abstract_count = len(abstract_found) if not has_concrete_anchor else 0

    # Transparent rule-based flags
    flags: list[str] = []
    if avg_sentence_words > cfg.max_avg_sentence_words:
        flags.append("high_sentence_complexity")
    if terminology_density > cfg.max_terminology_density_per_100_words:
        flags.append("excessive_technical_terminology")
    if concept_density > cfg.max_concepts_per_100_words:
        flags.append("excessive_concept_density")
    if word_count > cfg.max_section_words:
        flags.append("overly_long_section")
    if unanchored_abstract_count > cfg.max_abstract_without_anchor:
        flags.append("unanchored_abstract_concepts")

    if len(flags) >= 3 or (terminology_density > cfg.max_terminology_density_per_100_words * 1.5):
        complexity_class = "Excessive"
    elif len(flags) == 2:
        complexity_class = "High"
    elif len(flags) == 1:
        complexity_class = "Moderate"
    else:
        complexity_class = "Low"

    return {
        "ok": True,
        "assesses_material_only": True,
        "measures_student_ability": False,
        "source_ref": source_ref,
        "complexity_classification": complexity_class,
        "metrics": {
            "word_count": word_count,
            "sentence_count": sentence_count,
            "avg_sentence_words": avg_sentence_words,
            "long_sentence_count": len(long_sentences),
            "technical_term_count": len(tech_hits),
            "unique_technical_terms": unique_tech_terms,
            "terminology_density_per_100_words": terminology_density,
            "concept_count": concept_count,
            "concept_density_per_100_words": concept_density,
            "abstract_concepts_detected": abstract_found,
            "has_concrete_anchor": has_concrete_anchor,
        },
        "cognitive_load_flags": flags,
        "rules_applied": asdict(cfg),
    }
