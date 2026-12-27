"""Ingest local textbook PDF folders into backend/data/textbooks/ divided by chapters and topics."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from pypdf import PdfReader

BASE_DIR = Path(__file__).resolve().parent
TEXTBOOKS_DATA_DIR = BASE_DIR / "data" / "textbooks"
CATALOG_PATH = TEXTBOOKS_DATA_DIR / "catalog.json"

DEFAULT_SOURCES = [
    {
        "id": "hecu1dd",
        "title": "Curiosity — Science (Class 8)",
        "subject": "Science",
        "grade": "Class 8",
        "source_dir": Path(r"C:\Users\SODHAN KRISHNA\OneDrive\Documents\textbooks_8thclass\hecu1dd\hecu1dd"),
        "chapter_pattern": re.compile(r"^hecu1(\d{2})\.pdf$", re.IGNORECASE),
    },
    {
        "id": "jemh1dd",
        "title": "Mathematics Textbook (jemh1dd)",
        "subject": "Mathematics",
        "grade": "Class 8 / NCERT",
        "source_dir": Path(r"C:\Users\SODHAN KRISHNA\OneDrive\Documents\textbooks_8thclass\jemh1dd"),
        "chapter_pattern": re.compile(r"^jemh1(\d{2})\.pdf$", re.IGNORECASE),
    },
]

_CHAPTER_LINE_RE = re.compile(r"Chapter\s+(\d+)\s*[—–-]\s*(.+)", re.IGNORECASE)
_SECTION_HEADING_RE = re.compile(r"^(\d+\.\d+)\s+([A-Z][^\n]{2,90})$")
_EXERCISE_HEADING_RE = re.compile(r"^(EXERCISE\s+\d+\.\d+)\b", re.IGNORECASE)
_ACTIVITY_HEADING_RE = re.compile(r"^(Activity\s+\d+\.\d+\s*:\s*[^\n]{2,90})$", re.IGNORECASE)

JEMH_CHAPTER_TITLES = {
    1: "Real Numbers",
    2: "Polynomials",
    3: "Pair of Linear Equations in Two Variables",
    4: "Quadratic Equations",
    5: "Arithmetic Progressions",
    6: "Triangles",
    7: "Coordinate Geometry",
    8: "Introduction to Trigonometry",
    9: "Some Applications of Trigonometry",
    10: "Circles",
    11: "Areas Related to Circles",
    12: "Surface Areas and Volumes",
    13: "Statistics",
    14: "Probability",
}


def _clean_text(text: str) -> str:
    text = text.replace("\u2009", " ").replace("\xa0", " ")
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in text.splitlines()]
    return "\n".join(ln for ln in lines if ln)


def _extract_chapter_title(pages_text: list[str], chapter_num: int, fallback: str, book_id: str = "") -> str:
    if book_id == "jemh1dd" and chapter_num in JEMH_CHAPTER_TITLES:
        return JEMH_CHAPTER_TITLES[chapter_num]
    for page_txt in pages_text[:3]:
        for ln in page_txt.splitlines():
            m = _CHAPTER_LINE_RE.search(ln)
            if m:
                return m.group(2).strip()
    # For jemh1dd: first non-empty uppercase line on page 1 (e.g. "REAL NUMBERS 1" or "POLYNOMIALS")
    if pages_text:
        for ln in pages_text[0].splitlines()[:6]:
            cleaned = re.sub(r"^\d+\s+|\s+\d+$", "", ln).strip()
            if (
                len(cleaned) >= 4
                and not cleaned.lower().startswith("curiosity")
                and cleaned.lower() != "mathematics"
                and not re.match(r"^\d+\.\d+", cleaned)
                and cleaned.upper() == cleaned
                and any(c.isalpha() for c in cleaned)
            ):
                return cleaned.title()
    return fallback


def _clean_topic_title(raw_title: str) -> str:
    title = re.sub(r"\s+Fig\.\s*\d+\.\d+.*$", "", raw_title).strip()
    for stop in (" Let us consider", " While taking", " The equation ", " Consider the following"):
        if stop in title:
            title = title.split(stop, 1)[0].strip()
    return title


def _split_into_topics(
    pages_text: list[str], chapter_num: int, chapter_title: str, book_id: str
) -> list[dict]:
    full_lines: list[str] = []
    for p_txt in pages_text:
        for ln in p_txt.splitlines():
            s = ln.strip()
            if not s:
                continue
            # Skip running headers/footers
            if s.startswith("Curiosity — Textbook of Science"):
                continue
            if _CHAPTER_LINE_RE.match(s):
                continue
            if re.fullmatch(r"\d+", s):
                continue
            full_lines.append(s)

    topics: list[dict] = []
    current_title = f"{chapter_num}.0 Chapter Overview"
    current_lines: list[str] = []

    def _flush():
        nonlocal current_lines
        body = "\n".join(current_lines).strip()
        if body and len(body) >= 40:
            idx = len(topics) + 1
            topics.append(
                {
                    "id": f"{book_id}-ch{chapter_num}-t{idx}",
                    "title": _clean_topic_title(current_title),
                    "summary": (body[:220] + "...") if len(body) > 220 else body,
                    "content": body[:4500],
                }
            )
        current_lines = []

    for i, ln in enumerate(full_lines):
        m_sec = _SECTION_HEADING_RE.match(ln)
        if m_sec:
            sec_num, sec_title = m_sec.group(1), m_sec.group(2).strip()
            if i + 1 < len(full_lines) and len(sec_title) < 42 and not sec_title.endswith((".", "?", "!")):
                nxt = full_lines[i + 1]
                if len(nxt) < 42 and nxt[0:1].isupper() and not _SECTION_HEADING_RE.match(nxt) and not nxt.startswith("Fig."):
                    sec_title = f"{sec_title} {nxt}".strip()
            _flush()
            current_title = f"{sec_num} {sec_title}"
            continue

        m_ex = _EXERCISE_HEADING_RE.match(ln)
        if m_ex and book_id == "jemh1dd":
            _flush()
            current_title = f"{m_ex.group(1).title()} (Practice Problems)"
            continue

        m_act = _ACTIVITY_HEADING_RE.match(ln)
        if m_act and not any(t["title"].startswith(f"{chapter_num}.") for t in topics):
            _flush()
            current_title = m_act.group(1).strip()
            continue

        current_lines.append(ln)

    _flush()

    # If a chapter (e.g. Science Ch 1) has only 1 topic, split into important thematic parts
    if len(topics) == 1 and len(full_lines) > 24:
        chunk_size = max(12, len(full_lines) // 3)
        part_names = [
            f"{chapter_num}.1 Introduction & Key Questions",
            f"{chapter_num}.2 Core Concepts & Exploration",
            f"{chapter_num}.3 Scientific Method & Summary",
        ]
        split_topics: list[dict] = []
        for idx in range(3):
            start = idx * chunk_size
            end = len(full_lines) if idx == 2 else (idx + 1) * chunk_size
            chunk = "\n".join(full_lines[start:end]).strip()
            if chunk:
                split_topics.append(
                    {
                        "id": f"{book_id}-ch{chapter_num}-t{idx+1}",
                        "title": part_names[idx],
                        "summary": (chunk[:220] + "...") if len(chunk) > 220 else chunk,
                        "content": chunk[:4500],
                    }
                )
        if split_topics:
            return split_topics

    if not topics:
        joined = "\n".join(full_lines).strip()
        topics.append(
            {
                "id": f"{book_id}-ch{chapter_num}-t1",
                "title": f"{chapter_num}.1 {chapter_title}",
                "summary": (joined[:220] + "...") if len(joined) > 220 else joined,
                "content": joined[:4500],
            }
        )
    return topics


def ingest_all() -> dict:
    TEXTBOOKS_DATA_DIR.mkdir(parents=True, exist_ok=True)
    books_out: list[dict] = []

    for src in DEFAULT_SOURCES:
        src_dir: Path = src["source_dir"]
        if not src_dir.exists():
            print(f"[WARN] Source directory not found: {src_dir}")
            continue

        book_dir = TEXTBOOKS_DATA_DIR / src["id"]
        book_dir.mkdir(parents=True, exist_ok=True)

        chapter_files: list[tuple[int, Path]] = []
        for f in sorted(src_dir.iterdir()):
            if not f.is_file() or f.suffix.lower() != ".pdf":
                continue
            dest = book_dir / f.name
            if not dest.exists() or dest.stat().st_size != f.stat().st_size:
                shutil.copy2(f, dest)
            m = src["chapter_pattern"].match(f.name)
            if m:
                chapter_files.append((int(m.group(1)), dest))

        chapter_files.sort(key=lambda item: item[0])
        chapters_out: list[dict] = []

        for ch_num, pdf_path in chapter_files:
            reader = PdfReader(str(pdf_path))
            pages_text = [_clean_text(p.extract_text() or "") for p in reader.pages]
            ch_title = _extract_chapter_title(
                pages_text, ch_num, f"Chapter {ch_num}", src["id"]
            )
            topics = _split_into_topics(pages_text, ch_num, ch_title, src["id"])
            chapters_out.append(
                {
                    "id": f"{src['id']}-ch{ch_num}",
                    "number": ch_num,
                    "title": f"Ch {ch_num}: {ch_title}",
                    "raw_title": ch_title,
                    "filename": pdf_path.name,
                    "page_count": len(reader.pages),
                    "download_url": f"/api/textbooks/{src['id']}/chapters/{src['id']}-ch{ch_num}/download",
                    "topics": topics,
                }
            )

        books_out.append(
            {
                "id": src["id"],
                "title": src["title"],
                "subject": src["subject"],
                "grade": src["grade"],
                "total_chapters": len(chapters_out),
                "chapters": chapters_out,
            }
        )

    catalog = {"books": books_out}
    CATALOG_PATH.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
    return catalog


if __name__ == "__main__":
    result = ingest_all()
    for b in result["books"]:
        total_topics = sum(len(c["topics"]) for c in b["chapters"])
        print(f"Book: {b['id']} ({b['title']}) -> {len(b['chapters'])} chapters, {total_topics} topics")
        for c in b["chapters"][:3]:
            print(f"  - {c['title']} ({len(c['topics'])} topics): {[t['title'] for t in c['topics'][:4]]}")
