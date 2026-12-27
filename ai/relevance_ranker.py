"""Relevance ranker for offline lesson and cached content retrieval."""

from __future__ import annotations

import re
from typing import Any


_STOP_WORDS = {
    "what", "when", "where", "which", "who", "whom", "whose", "why", "how",
    "this", "that", "these", "those", "with", "from", "into", "about", "does",
    "are", "was", "were", "have", "has", "had", "the", "and", "for", "you",
}


def _tokens(text: str) -> set[str]:
    return {
        tok
        for tok in re.findall(r"[\w\u0C00-\u0C7F]+", (text or "").lower())
        if len(tok) >= 3 and tok not in _STOP_WORDS
    }


def rank_lesson_matches(
    question: str,
    lessons: list[dict[str, Any]] | None,
    *,
    language: str = "te",
    subject: str | None = None,
    lesson_id: str | None = None,
) -> list[dict[str, Any]]:
    """Rank downloaded lesson summaries and sections by relevance score."""

    if not lessons:
        return []

    q_toks = _tokens(question)
    if not q_toks:
        return []

    clean_subj = (subject or "").strip().lower()
    clean_lid = (lesson_id or "").strip().lower()
    candidates: list[dict[str, Any]] = []

    for lesson in lessons:
        if not isinstance(lesson, dict):
            continue
        lid = str(lesson.get("id") or "").strip()
        l_subj = str(lesson.get("subject") or "").strip().lower()
        title = str(lesson.get("title_te") or lesson.get("title") or "").strip()
        summary = str(lesson.get("summary") or "").strip()

        context_bonus = 0
        if clean_lid and lid.lower() == clean_lid:
            context_bonus += 3
        if clean_subj and l_subj == clean_subj:
            context_bonus += 1

        if summary:
            overlap = len(q_toks & _tokens(f"{title} {lesson.get('title', '')} {summary}"))
            if overlap > 0:
                candidates.append(
                    {
                        "score": overlap * 2 + context_bonus,
                        "lesson_id": lid,
                        "snippet": f"[From Downloaded Lesson: {title or 'Lesson'}]\n{summary}",
                    }
                )

        content = lesson.get("content")
        sections = content.get("sections", []) if isinstance(content, dict) else []
        for sec in sections:
            if not isinstance(sec, dict):
                continue
            h_te = str(sec.get("heading_te") or "")
            h_en = str(sec.get("heading_en") or "")
            b_te = str(sec.get("body_te") or "")
            b_en = str(sec.get("body_en") or "")
            overlap = len(q_toks & _tokens(f"{h_te} {h_en} {b_te} {b_en}"))
            if overlap > 0:
                if language == "en":
                    heading = h_en or h_te or title
                    body = b_en or b_te
                elif language == "bilingual":
                    heading = f"{h_te} / {h_en}".strip(" /")
                    body = f"{b_te}\n{b_en}".strip()
                else:
                    heading = h_te or h_en or title
                    body = b_te or b_en
                if body:
                    candidates.append(
                        {
                            "score": overlap * 3 + context_bonus,
                            "lesson_id": lid,
                            "snippet": f"[From Downloaded Lesson: {heading}]\n{body}",
                        }
                    )

    candidates.sort(key=lambda item: item["score"], reverse=True)
    return candidates
