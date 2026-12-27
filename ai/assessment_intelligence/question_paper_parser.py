"""Question paper parser and syllabus topic/difficulty classifier."""

from __future__ import annotations

import re
from collections import Counter
from typing import Any

from ai.exam_intelligence.exam_question_selector import _infer_cognitive_category
from ai.exam_intelligence.syllabus_analyzer import DEFAULT_CLASS8_SCIENCE_SYLLABUS

_TOPIC_KEYWORDS: dict[str, tuple[str, ...]] = {
    "Electric Charge": ("electric charge", "static charge", "like charges", "unlike charges", "electrostatic"),
    "Electric Current": ("electric current", "ammeter", "ampere", "flow of charge", "closed circuit", "current"),
    "Voltage": ("voltage", "potential difference", "volt", "voltmeter", "battery"),
    "Resistance": ("resistance", "resistor", "ohm", "opposes the flow"),
    "Force and Pressure": ("force", "pressure", "pascal", "area", "newton"),
    "Friction": ("friction", "lubricant", "grip", "grooves", "sliding", "rolling"),
    "Sound": ("sound", "vibration", "frequency", "amplitude", "vacuum", "decibel"),
    "Reflection of Light": ("reflection", "light", "mirror", "incidence", "refraction"),
    "Cell Structure": ("cell", "nucleus", "cytoplasm", "cell wall", "cell membrane", "organelle"),
    "Photosynthesis": ("photosynthesis", "chlorophyll", "stomata", "sunlight", "oxygen"),
}

_MARKS_RE = re.compile(r"[\[(]\s*(\d+)\s*(?:marks?|m)\s*[\])]", re.IGNORECASE)
_QUESTION_START_RE = re.compile(r"^(?:Q\.?\s*)?(\d+)\s*[.)]\s+(.+)$", re.IGNORECASE)
_SECTION_RE = re.compile(r"^(?:section|part)\s+([a-z0-9]+)(?:\s*[-:]\s*(.+))?$", re.IGNORECASE)
_OPTION_RE = re.compile(r"^\(?([a-dA-D])[).]\s+(.+)$")


def classify_question_topic(
    question_text: str,
    *,
    syllabus: tuple[dict[str, Any], ...] | list[dict[str, Any]] = DEFAULT_CLASS8_SCIENCE_SYLLABUS,
) -> tuple[str, str]:
    """Classify a question into (topic, chapter) using syllabus and keyword matching."""
    lower = question_text.lower()
    topic_to_chapter: dict[str, str] = {}
    for ch in syllabus:
        for t in ch.get("topics", []):
            t_name = t["topic"] if isinstance(t, dict) else str(t)
            topic_to_chapter[t_name] = ch["chapter"]

    best_topic = "General"
    best_hits = 0
    for topic, keywords in _TOPIC_KEYWORDS.items():
        hits = sum(1 for kw in keywords if kw in lower)
        if hits > best_hits:
            best_hits = hits
            best_topic = topic

    if best_topic == "General":
        for t_name in topic_to_chapter:
            if t_name.lower() in lower:
                best_topic = t_name
                break

    return best_topic, topic_to_chapter.get(best_topic, "General")


def classify_question_difficulty(question_text: str, marks: int = 1) -> str:
    """Classify question difficulty as easy, medium, or hard."""
    lower = question_text.lower()
    if marks >= 4 or any(w in lower for w in ("calculate", "derive", "numerical", "analyse", "analyze", "justify")):
        return "hard"
    if marks >= 2 or any(w in lower for w in ("explain", "describe", "compare", "differentiate", "why")):
        return "medium"
    if any(w in lower for w in ("define", "name", "list", "state", "what is", "which")):
        return "easy"
    return "medium"


def parse_question_paper(
    raw_text: str,
    *,
    default_marks: int = 1,
) -> dict[str, Any]:
    """Parse raw question paper text into structured, classified question objects."""
    if not isinstance(raw_text, str) or not raw_text.strip():
        return {
            "question_count": 0,
            "total_marks": 0,
            "questions": [],
            "topic_distribution": {},
            "difficulty_distribution": {},
        }

    default_marks = max(1, int(default_marks))
    questions: list[dict[str, Any]] = []
    current_section = "General"
    current_q: dict[str, Any] | None = None

    def _flush() -> None:
        nonlocal current_q
        if current_q is None:
            return
        q_text = current_q["question"].strip()
        marks = current_q["marks"]
        topic, chapter = classify_question_topic(q_text)
        diff = classify_question_difficulty(q_text, marks=marks)
        cog = _infer_cognitive_category(q_text, diff)
        q_type = "mcq" if len(current_q["options"]) >= 2 else ("short_answer" if marks <= 2 else "long_answer")
        questions.append({
            "question_number": current_q["number"],
            "section": current_q["section"],
            "question": q_text,
            "options": current_q["options"],
            "question_type": q_type,
            "marks": marks,
            "topic": topic,
            "chapter": chapter,
            "difficulty": diff,
            "cognitive_category": cog,
        })
        current_q = None

    for raw_line in raw_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        sec_match = _SECTION_RE.match(line)
        if sec_match:
            _flush()
            sec_label = sec_match.group(1).upper()
            sec_desc = sec_match.group(2)
            current_section = f"Section {sec_label}" + (f" ({sec_desc.strip()})" if sec_desc else "")
            continue

        q_match = _QUESTION_START_RE.match(line)
        if q_match:
            _flush()
            q_num = int(q_match.group(1))
            body = q_match.group(2).strip()
            marks = default_marks
            m_match = _MARKS_RE.search(body)
            if m_match:
                marks = max(1, int(m_match.group(1)))
                body = _MARKS_RE.sub("", body).strip()
            current_q = {
                "number": q_num,
                "section": current_section,
                "question": body,
                "marks": marks,
                "options": [],
            }
            continue

        opt_match = _OPTION_RE.match(line)
        if opt_match and current_q is not None:
            current_q["options"].append(opt_match.group(2).strip())
            continue

        if current_q is not None:
            current_q["question"] = f"{current_q['question']} {line}".strip()

    _flush()

    topic_dist = dict(Counter(q["topic"] for q in questions))
    diff_dist = dict(Counter(q["difficulty"] for q in questions))

    return {
        "question_count": len(questions),
        "total_marks": sum(q["marks"] for q in questions),
        "questions": questions,
        "topic_distribution": topic_dist,
        "difficulty_distribution": diff_dist,
    }


def analyze_question_paper_coverage(
    parsed_paper: dict[str, Any],
    *,
    syllabus: tuple[dict[str, Any], ...] | list[dict[str, Any]] = DEFAULT_CLASS8_SCIENCE_SYLLABUS,
) -> dict[str, Any]:
    """Check which syllabus topics are covered or missing in a parsed question paper."""
    syllabus_topics = [
        (t["topic"] if isinstance(t, dict) else str(t))
        for ch in syllabus
        for t in ch.get("topics", [])
    ]
    covered_lower = {
        str(q.get("topic") or "").strip().lower()
        for q in parsed_paper.get("questions", [])
    }
    covered = [t for t in syllabus_topics if t.lower() in covered_lower]
    missing = [t for t in syllabus_topics if t.lower() not in covered_lower]
    total = len(syllabus_topics)
    return {
        "total_syllabus_topics": total,
        "covered_count": len(covered),
        "coverage_percent": round((len(covered) / total) * 100.0, 1) if total else 0.0,
        "covered_syllabus_topics": covered,
        "missing_syllabus_topics": missing,
    }
