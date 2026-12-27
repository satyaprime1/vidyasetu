"""Textbook catalog, topic-context retrieval, PDF upload, and offline download routes."""

from __future__ import annotations

import json
import re
from pathlib import Path

from flask import Blueprint, jsonify, request, send_file
from pypdf import PdfReader
from werkzeug.utils import secure_filename

from services.authorization import require_auth

from ingest_textbooks import (
    CATALOG_PATH,
    TEXTBOOKS_DATA_DIR,
    _clean_text,
    _extract_chapter_title,
    _split_into_topics,
)
from services.validation import error_response
from services.chapter_test_service import (
    cache_key,
    get_or_generate_chapter_test,
    load_tests_cache,
)

textbooks_bp = Blueprint("textbooks", __name__, url_prefix="/api")


def _load_catalog() -> dict:
    if not CATALOG_PATH.exists():
        return {"books": []}
    try:
        return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {"books": []}


def _save_catalog(catalog: dict) -> None:
    TEXTBOOKS_DATA_DIR.mkdir(parents=True, exist_ok=True)
    CATALOG_PATH.write_text(
        json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def _find_book(catalog: dict, book_id: str) -> dict | None:
    return next((b for b in catalog.get("books", []) if b.get("id") == book_id), None)


def _find_chapter(book: dict, chapter_id: str) -> dict | None:
    return next(
        (c for c in book.get("chapters", []) if c.get("id") == chapter_id), None
    )


@textbooks_bp.route("/textbooks", methods=["GET"])
def list_textbooks():
    """Return all uploaded textbooks with chapters and topic summaries."""
    catalog = _load_catalog()
    books_summary = []
    for b in catalog.get("books", []):
        chapters_summary = []
        for c in b.get("chapters", []):
            chapters_summary.append(
                {
                    "id": c.get("id"),
                    "number": c.get("number"),
                    "title": c.get("title"),
                    "filename": c.get("filename"),
                    "page_count": c.get("page_count"),
                    "download_url": c.get("download_url"),
                    "topics": [
                        {
                            "id": t.get("id"),
                            "title": t.get("title"),
                            "summary": t.get("summary"),
                        }
                        for t in c.get("topics", [])
                    ],
                }
            )
        books_summary.append(
            {
                "id": b.get("id"),
                "title": b.get("title"),
                "subject": b.get("subject"),
                "grade": b.get("grade"),
                "total_chapters": len(chapters_summary),
                "chapters": chapters_summary,
            }
        )
    return jsonify({"status": "success", "books": books_summary}), 200


@textbooks_bp.route(
    "/textbooks/<book_id>/chapters/<chapter_id>/topics/<topic_id>", methods=["GET"]
)
def get_topic_detail(book_id: str, chapter_id: str, topic_id: str):
    """Return full extracted content for a specific textbook topic."""
    catalog = _load_catalog()
    book = _find_book(catalog, book_id)
    if not book:
        return error_response("Textbook not found", 404)
    chapter = _find_chapter(book, chapter_id)
    if not chapter:
        return error_response("Chapter not found", 404)
    topic = next(
        (t for t in chapter.get("topics", []) if t.get("id") == topic_id), None
    )
    if not topic:
        return error_response("Topic not found", 404)

    return (
        jsonify(
            {
                "status": "success",
                "book": {
                    "id": book.get("id"),
                    "title": book.get("title"),
                    "subject": book.get("subject"),
                },
                "chapter": {
                    "id": chapter.get("id"),
                    "title": chapter.get("title"),
                    "download_url": chapter.get("download_url"),
                },
                "topic": topic,
            }
        ),
        200,
    )


@textbooks_bp.route(
    "/textbooks/<book_id>/chapters/<chapter_id>/download", methods=["GET"]
)
def download_chapter_pdf(book_id: str, chapter_id: str):
    """Download the stored chapter PDF for offline study."""
    catalog = _load_catalog()
    book = _find_book(catalog, book_id)
    if not book:
        return error_response("Textbook not found", 404)
    chapter = _find_chapter(book, chapter_id)
    if not chapter:
        return error_response("Chapter not found", 404)

    safe_book = secure_filename(book_id)
    safe_file = secure_filename(chapter.get("filename", ""))
    pdf_path = (TEXTBOOKS_DATA_DIR / safe_book / safe_file).resolve()
    if not pdf_path.exists() or not str(pdf_path).startswith(
        str(TEXTBOOKS_DATA_DIR.resolve())
    ):
        return error_response("Chapter PDF file not found", 404)

    return send_file(
        str(pdf_path),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=safe_file,
    )


@textbooks_bp.route("/textbooks/upload", methods=["POST"])
@require_auth(roles={"admin"})
def upload_textbook_chapter():
    """Upload a chapter PDF, extract chapters/topics, and save to the textbook catalog."""
    uploaded = request.files.get("file")
    if uploaded is None or not uploaded.filename:
        return error_response("A PDF 'file' is required", 400)

    filename = secure_filename(uploaded.filename)
    if not filename.lower().endswith(".pdf"):
        return error_response("Only PDF files are supported", 400)

    raw_book_id = (request.form.get("book_id") or "custom-book").strip()
    book_id = re.sub(r"[^a-zA-Z0-9_-]+", "-", raw_book_id).strip("-").lower() or "custom-book"
    book_title = (request.form.get("title") or book_id.replace("-", " ").title()).strip()
    subject = (request.form.get("subject") or "General").strip()
    grade = (request.form.get("grade") or "Class 8").strip()

    book_dir = TEXTBOOKS_DATA_DIR / book_id
    book_dir.mkdir(parents=True, exist_ok=True)
    dest_path = book_dir / filename
    uploaded.save(str(dest_path))

    try:
        reader = PdfReader(str(dest_path))
        pages_text = [_clean_text(p.extract_text() or "") for p in reader.pages]
    except Exception:
        return error_response("Failed to parse uploaded PDF", 400)

    catalog = _load_catalog()
    book = _find_book(catalog, book_id)
    if book is None:
        book = {
            "id": book_id,
            "title": book_title,
            "subject": subject,
            "grade": grade,
            "total_chapters": 0,
            "chapters": [],
        }
        catalog.setdefault("books", []).append(book)

    next_num = len(book["chapters"]) + 1
    ch_title = _extract_chapter_title(
        pages_text, next_num, Path(filename).stem.replace("_", " ").title()
    )
    ch_id = f"{book_id}-ch{next_num}"
    topics = _split_into_topics(pages_text, next_num, ch_title, book_id)
    chapter_entry = {
        "id": ch_id,
        "number": next_num,
        "title": f"Ch {next_num}: {ch_title}",
        "raw_title": ch_title,
        "filename": filename,
        "page_count": len(reader.pages),
        "download_url": f"/api/textbooks/{book_id}/chapters/{ch_id}/download",
        "topics": topics,
    }
    book["chapters"].append(chapter_entry)
    book["total_chapters"] = len(book["chapters"])
    _save_catalog(catalog)

    return jsonify({"status": "success", "book_id": book_id, "chapter": chapter_entry}), 201


@textbooks_bp.route("/textbooks/tests/bundle", methods=["GET"])
def get_chapter_tests_bundle():
    """Return all cached/pre-solved chapter-wise tests for offline fallback."""
    cache = load_tests_cache()
    lang = (request.args.get("language") or "").strip().lower()
    tests_map = cache.get("tests", {})
    if lang in ("en", "te"):
        tests_map = {k: v for k, v in tests_map.items() if v.get("language") == lang}
    return (
        jsonify(
            {
                "status": "success",
                "count": len(tests_map),
                "tests": tests_map,
            }
        ),
        200,
    )


@textbooks_bp.route(
    "/textbooks/<book_id>/chapters/<chapter_id>/test", methods=["GET", "POST"]
)
def chapter_test_endpoint(book_id: str, chapter_id: str):
    """Fetch cached or AI-generate a 20-question chapter test (10 Easy, 5 Medium, 5 Hard)."""
    catalog = _load_catalog()
    book = _find_book(catalog, book_id)
    if not book:
        return error_response("Textbook not found", 404)
    chapter = _find_chapter(book, chapter_id)
    if not chapter:
        return error_response("Chapter not found", 404)

    body = request.get_json(silent=True) if request.method == "POST" else {}
    body = body if isinstance(body, dict) else {}
    raw_lang = (body.get("language") or request.args.get("language") or "en").strip().lower()
    language = "te" if raw_lang == "te" else "en"
    force_refresh = bool(body.get("force_refresh", False))

    if request.method == "GET":
        cache = load_tests_cache()
        existing = cache.get("tests", {}).get(cache_key(book_id, chapter_id, language))
        if not existing:
            return error_response("Chapter test not cached yet", 404)
        return jsonify({"status": "success", "source": "cached_ai", "test": existing}), 200

    try:
        test_payload, source = get_or_generate_chapter_test(
            book, chapter, language=language, force_refresh=force_refresh
        )
        return (
            jsonify(
                {
                    "status": "success",
                    "source": source,
                    "test": test_payload,
                }
            ),
            200,
        )
    except Exception as exc:
        # If live generation fails (e.g. offline/rate limit), fall back to cached copy if present
        cache = load_tests_cache()
        existing = cache.get("tests", {}).get(cache_key(book_id, chapter_id, language))
        if existing:
            return jsonify({"status": "success", "source": "cached_ai", "test": existing}), 200
        return error_response(f"Failed to generate chapter test: {exc}", 503)
