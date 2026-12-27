"""Phase 3 — Curriculum & Syllabus Understanding Engine."""

from __future__ import annotations

import hashlib
import re
from typing import Any

_PAGE_MARKER_RE = re.compile(r"\[page\s+(\d+)\]", re.IGNORECASE)
_CHAPTER_RE = re.compile(r"^(?:chapter|unit)\s*\d*[:.\-]?\s*(.+)$", re.IGNORECASE)
_OUTCOME_RE = re.compile(r"^(?:lo|outcome|objective|\d+[.)]|[-*])\s*(.+)$", re.IGNORECASE)
_YEAR_RE = re.compile(r"\b(20\d{2}\s*[-–]\s*20\d{2}|20\d{2})\b")

SUPPORTED_FORMATS = {"text", "pdf_text", "docx_text", "structured"}

_TERM_SYNONYMS: dict[str, str] = {
    "potential difference": "Voltage",
    "electrical resistance": "Resistance",
    "electric flow": "Electric Current",
}


def _normalize_term(text: str) -> tuple[str, list[str]]:
    notes: list[str] = []
    cleaned = text.strip()
    lower = cleaned.lower()
    for alt, canonical in _TERM_SYNONYMS.items():
        if alt in lower:
            notes.append(f"Terminology variation '{alt}' normalized alongside '{canonical}'.")
    return cleaned, notes


def parse_curriculum_document(
    source_data: str | dict[str, Any],
    *,
    source_name: str = "supplied_curriculum",
    version: str = "v1",
    is_official: bool = False,
    format_type: str = "auto",
) -> dict[str, Any]:
    """Parse plain/PDF/DOCX-extracted text or structured syllabus into traceable chapters and outcomes."""
    fmt = format_type.strip().lower()
    if fmt != "auto" and fmt not in SUPPORTED_FORMATS:
        return {
            "ok": False,
            "error": f"Unsupported document format '{format_type}'.",
            "source_name": source_name,
            "version": version,
            "is_official": is_official,
            "chapters": [],
            "learning_outcomes": [],
            "warnings": [f"Unsupported format: {format_type}"],
        }

    if not isinstance(source_data, (str, dict)) or (isinstance(source_data, str) and not source_data.strip()):
        return {
            "ok": False,
            "error": "Unreadable or empty curriculum document.",
            "source_name": source_name,
            "version": version,
            "is_official": is_official,
            "chapters": [],
            "learning_outcomes": [],
            "warnings": ["Document is empty or unreadable."],
        }

    warnings: list[str] = []
    chapters: list[dict[str, Any]] = []
    outcomes: list[dict[str, Any]] = []
    seen_sections: set[str] = set()
    duplicate_sections: list[str] = []

    academic_year: str | None = None
    if isinstance(source_data, dict):
        subject = str(source_data.get("subject") or "General").strip()
        grade = str(source_data.get("grade") or source_data.get("class") or "Class 8").strip()
        academic_year = str(source_data.get("academic_year")).strip() if source_data.get("academic_year") else None
        raw_chapters = source_data.get("chapters") or []
        if not raw_chapters:
            return {
                "ok": False,
                "error": "Structured curriculum document contains no chapters.",
                "source_name": source_name,
                "version": version,
                "is_official": is_official,
                "chapters": [],
                "learning_outcomes": [],
                "warnings": ["No chapters present in structured document."],
            }
        for ch_idx, ch in enumerate(raw_chapters, start=1):
            if not isinstance(ch, dict):
                continue
            ch_title = str(ch.get("chapter") or ch.get("title") or f"Chapter {ch_idx}").strip()
            ch_key = ch_title.lower()
            if ch_key in seen_sections:
                duplicate_sections.append(ch_title)
                warnings.append(f"Duplicate section detected: '{ch_title}'.")
                continue
            seen_sections.add(ch_key)

            page_ref = ch.get("page") or ch.get("page_ref")
            concepts = [str(c).strip() for c in (ch.get("concepts") or ch.get("topics") or []) if str(c).strip()]
            raw_outs = ch.get("learning_outcomes") or ch.get("outcomes") or []
            ch_outcomes: list[dict[str, Any]] = []
            for o_idx, lo in enumerate(raw_outs, start=1):
                lo_text = lo.get("description") if isinstance(lo, dict) else str(lo)
                lo_text, term_notes = _normalize_term(str(lo_text or ""))
                warnings.extend(term_notes)
                if len(lo_text.split()) < 3:
                    warnings.append(f"Ambiguous or too-short learning outcome in '{ch_title}': '{lo_text}'.")
                lo_id = (
                    str(lo.get("outcome_id"))
                    if isinstance(lo, dict) and lo.get("outcome_id")
                    else f"LO-{ch_idx}.{o_idx}"
                )
                lo_obj = {
                    "outcome_id": lo_id,
                    "subject": subject,
                    "grade": grade,
                    "chapter": ch_title,
                    "description": lo_text,
                    "concepts": (
                        [str(c) for c in lo.get("concepts", [])]
                        if isinstance(lo, dict) and lo.get("concepts")
                        else concepts
                    ),
                    "expected_cognitive_level": (
                        lo.get("expected_cognitive_level", "Understanding")
                        if isinstance(lo, dict)
                        else "Understanding"
                    ),
                    "practical_required": bool(lo.get("practical_required", False)) if isinstance(lo, dict) else False,
                    "source_ref": source_name,
                    "page_ref": (lo.get("page_ref") if isinstance(lo, dict) else None) or page_ref,
                }
                ch_outcomes.append(lo_obj)
                outcomes.append(lo_obj)

            chapters.append(
                {
                    "chapter": ch_title,
                    "unit": ch.get("unit"),
                    "concepts": concepts,
                    "prerequisites": list(ch.get("prerequisites") or []),
                    "page_ref": page_ref,
                    "source_ref": source_name,
                    "learning_outcomes": ch_outcomes,
                }
            )
    else:
        # Plain text / PDF-extracted text parsing
        text = str(source_data)
        if sum(1 for c in text if c.isalnum()) < 15:
            return {
                "ok": False,
                "error": "Unreadable curriculum text (insufficient alphanumeric content).",
                "source_name": source_name,
                "version": version,
                "is_official": is_official,
                "chapters": [],
                "learning_outcomes": [],
                "warnings": ["Unreadable document text."],
            }

        subject = "Science" if "science" in text.lower() else ("Mathematics" if "math" in text.lower() else "General")
        grade = "Class 8" if "class 8" in text.lower() or "grade 8" in text.lower() else "Unspecified"
        ym = _YEAR_RE.search(text)
        academic_year = ym.group(1) if ym else None
        current_page: int | None = None
        pages_seen: list[int] = []
        current_chapter: dict[str, Any] | None = None

        for line in text.splitlines():
            stripped = line.strip()
            if not stripped:
                continue
            pm = _PAGE_MARKER_RE.search(stripped)
            if pm:
                current_page = int(pm.group(1))
                pages_seen.append(current_page)
                continue

            cm = _CHAPTER_RE.match(stripped)
            if cm:
                ch_title = cm.group(1).strip()
                if ch_title.lower() in seen_sections:
                    duplicate_sections.append(ch_title)
                    warnings.append(f"Duplicate chapter detected: '{ch_title}'.")
                    continue
                seen_sections.add(ch_title.lower())
                current_chapter = {
                    "chapter": ch_title,
                    "concepts": [],
                    "prerequisites": [],
                    "page_ref": current_page,
                    "source_ref": source_name,
                    "learning_outcomes": [],
                }
                chapters.append(current_chapter)
                continue

            om = _OUTCOME_RE.match(stripped)
            if om and current_chapter is not None:
                lo_text, term_notes = _normalize_term(om.group(1))
                warnings.extend(term_notes)
                lo_id = f"LO-{len(chapters)}.{len(current_chapter['learning_outcomes']) + 1}"
                lo_obj = {
                    "outcome_id": lo_id,
                    "subject": subject,
                    "grade": grade,
                    "chapter": current_chapter["chapter"],
                    "description": lo_text,
                    "concepts": [],
                    "expected_cognitive_level": "Applying" if any(w in lo_text.lower() for w in ("calculate", "apply", "experiment", "relationship")) else "Understanding",
                    "practical_required": any(w in lo_text.lower() for w in ("experiment", "activity", "circuit", "lab", "project")),
                    "source_ref": source_name,
                    "page_ref": current_page,
                }
                current_chapter["learning_outcomes"].append(lo_obj)
                outcomes.append(lo_obj)

        if len(pages_seen) >= 2:
            expected_pages = set(range(min(pages_seen), max(pages_seen) + 1))
            missing_pages = sorted(expected_pages - set(pages_seen))
            if missing_pages:
                warnings.append(f"Missing page numbers detected: {missing_pages}.")

        if not chapters:
            return {
                "ok": False,
                "error": "No chapters or learning outcomes could be extracted.",
                "source_name": source_name,
                "version": version,
                "is_official": is_official,
                "chapters": [],
                "learning_outcomes": [],
                "warnings": warnings or ["No structured chapters found."],
            }

    doc_hash = hashlib.sha256(str(source_data).encode("utf-8")).hexdigest()[:16]

    # Deterministic chunking metadata for large plain-text documents
    chunks: list[dict[str, Any]] = []
    if isinstance(source_data, str) and len(source_data) > 1500:
        lines = source_data.splitlines(keepends=True)
        buf: list[str] = []
        buf_len = 0
        for ln in lines:
            if buf_len + len(ln) > 1500 and buf:
                chunks.append({"chunk_index": len(chunks), "char_count": buf_len, "text": "".join(buf)})
                buf = []
                buf_len = 0
            buf.append(ln)
            buf_len += len(ln)
        if buf:
            chunks.append({"chunk_index": len(chunks), "char_count": buf_len, "text": "".join(buf)})

    return {
        "ok": True,
        "source_name": source_name,
        "version": version,
        "version_hash": doc_hash,
        "is_official": is_official,
        "subject": subject,
        "grade": grade,
        "academic_year": academic_year,
        "chapters": chapters,
        "learning_outcomes": outcomes,
        "duplicate_sections": duplicate_sections,
        "chunk_count": len(chunks) if chunks else 1,
        "chunks": chunks,
        "warnings": warnings,
    }
