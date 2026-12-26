"""Lesson retrieval routes for VidyaSetu."""

import json
import math
import sqlite3
from flask import Blueprint, current_app, jsonify, request
from database import get_db_connection
from services.validation import error_response, parse_positive_int

lessons_bp = Blueprint("lessons", __name__, url_prefix="/api")

ALLOWED_LIST_PARAMS = {"subject", "class", "grade", "page", "limit", "q"}


def _escape_like(term):
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _derive_language_info(has_en, has_te):
    has_en = bool(has_en)
    has_te = bool(has_te)
    if has_en and has_te:
        language = "bilingual"
    elif has_te:
        language = "te"
    else:
        language = "en"
    return language, {"en": has_en, "te": has_te}


def _parse_pagination_params():
    """Validate and return (page, limit, error_message)."""
    default_limit = int(current_app.config.get("DEFAULT_PAGE_SIZE", 10))
    max_limit = int(current_app.config.get("MAX_PAGE_SIZE", 50))

    raw_page = request.args.get("page")
    if raw_page is None:
        page = 1
    else:
        page, err = parse_positive_int(raw_page, "page")
        if err:
            return None, None, err

    raw_limit = request.args.get("limit")
    if raw_limit is None:
        limit = default_limit
    else:
        limit, err = parse_positive_int(raw_limit, "limit")
        if err:
            return None, None, err
        if limit > max_limit:
            return (
                None,
                None,
                f"'limit' cannot exceed maximum page size of {max_limit}",
            )

    return page, limit, None


@lessons_bp.route("/lessons", methods=["GET"])
def list_lessons():
    """Return paginated lessons from SQLite with optional subject and class filtering."""
    unexpected_params = set(request.args.keys()) - ALLOWED_LIST_PARAMS
    if unexpected_params:
        return error_response(
            f"Unsupported query parameter(s): {', '.join(sorted(unexpected_params))}",
            400,
        )

    page, limit, pagination_err = _parse_pagination_params()
    if pagination_err:
        return error_response(pagination_err, 400)

    subject = request.args.get("subject")
    class_filter = request.args.get("class")
    grade_filter = request.args.get("grade")
    search_q = request.args.get("q")

    if (
        class_filter is not None
        and grade_filter is not None
        and class_filter.strip() != grade_filter.strip()
    ):
        return error_response(
            "Conflicting 'class' and 'grade' query parameters provided",
            400,
        )

    effective_class = class_filter if class_filter is not None else grade_filter

    if subject is not None and not subject.strip():
        return error_response("'subject' query parameter cannot be empty", 400)
    if effective_class is not None and not effective_class.strip():
        return error_response("'class' query parameter cannot be empty", 400)
    if search_q is not None:
        if not search_q.strip():
            return error_response("'q' query parameter cannot be empty", 400)
        if len(search_q.strip()) > 100:
            return error_response("'q' query parameter cannot exceed 100 characters", 400)

    where_clauses = ["1=1"]
    params = []

    if subject is not None:
        where_clauses.append("LOWER(subject) = LOWER(?)")
        params.append(subject.strip())
    if effective_class is not None:
        where_clauses.append("LOWER(grade) = LOWER(?)")
        params.append(effective_class.strip())
    if search_q is not None:
        like_pattern = f"%{_escape_like(search_q.strip().lower())}%"
        where_clauses.append(
            "(LOWER(title) LIKE ? ESCAPE '\\' "
            "OR LOWER(COALESCE(telugu_title, '')) LIKE ? ESCAPE '\\' "
            "OR LOWER(COALESCE(summary, '')) LIKE ? ESCAPE '\\' "
            "OR LOWER(lesson_code) LIKE ? ESCAPE '\\')"
        )
        params.extend([like_pattern, like_pattern, like_pattern, like_pattern])

    where_sql = " AND ".join(where_clauses)
    offset = (page - 1) * limit

    count_query = f"SELECT COUNT(*) AS total FROM lessons WHERE {where_sql};"
    data_query = (
        "SELECT id, lesson_code, subject, grade, title, telugu_title, summary, version, "
        "(content_en IS NOT NULL AND TRIM(content_en) != '') AS has_en, "
        "(content_te IS NOT NULL AND TRIM(content_te) != '') AS has_te "
        f"FROM lessons WHERE {where_sql} ORDER BY id ASC LIMIT ? OFFSET ?;"
    )

    try:
        conn = get_db_connection(current_app.config.get("DATABASE_PATH"))
        try:
            total_lessons = conn.execute(count_query, params).fetchone()["total"]
            rows = conn.execute(data_query, [*params, limit, offset]).fetchall()
        finally:
            conn.close()
    except sqlite3.Error as exc:
        return error_response(f"Database error while fetching lessons: {exc}", 500)

    lessons = []
    for row in rows:
        language, content_available = _derive_language_info(
            row["has_en"], row["has_te"]
        )
        lessons.append(
            {
                "id": row["id"],
                "lesson_code": row["lesson_code"],
                "title": row["title"],
                "telugu_title": row["telugu_title"],
                "subject": row["subject"],
                "class": row["grade"],
                "language": language,
                "content_available": content_available,
                "summary": row["summary"],
                "version": row["version"],
            }
        )

    total_pages = math.ceil(total_lessons / limit) if total_lessons > 0 else 0

    return (
        jsonify(
            {
                "status": "success",
                "lessons": lessons,
                "current_page": page,
                "page_size": limit,
                "total_lessons": total_lessons,
                "total_pages": total_pages,
                "has_next": page < total_pages,
                "has_previous": page > 1 and total_pages > 0,
            }
        ),
        200,
    )


@lessons_bp.route("/lessons/<lesson_id>", methods=["GET"])
def get_lesson_detail(lesson_id):
    """Return full lesson details and public quiz questions (without answers)."""
    parsed_id, err = parse_positive_int(lesson_id, "lesson_id")
    if err:
        return error_response(err, 400)

    try:
        conn = get_db_connection(current_app.config.get("DATABASE_PATH"))
        try:
            lesson_row = conn.execute(
                "SELECT id, lesson_code, subject, grade, title, telugu_title, summary, "
                "content_en, content_te, version, created_at, updated_at "
                "FROM lessons WHERE id = ?;",
                (parsed_id,),
            ).fetchone()

            if lesson_row is None:
                return error_response("Lesson not found", 404)

            quiz_row = conn.execute(
                "SELECT id, title FROM quizzes WHERE lesson_id = ?;",
                (parsed_id,),
            ).fetchone()

            quiz_payload = None
            if quiz_row is not None:
                question_rows = conn.execute(
                    "SELECT id, question_text, options_json FROM quiz_questions "
                    "WHERE quiz_id = ? ORDER BY id ASC;",
                    (quiz_row["id"],),
                ).fetchall()
                quiz_payload = {
                    "id": quiz_row["id"],
                    "title": quiz_row["title"],
                    "questions": [
                        {
                            "id": q["id"],
                            "question_text": q["question_text"],
                            "options": json.loads(q["options_json"]),
                        }
                        for q in question_rows
                    ],
                }
        finally:
            conn.close()
    except sqlite3.Error as exc:
        return error_response(f"Database error while fetching lesson: {exc}", 500)

    language, content_available = _derive_language_info(
        bool(lesson_row["content_en"] and str(lesson_row["content_en"]).strip()),
        bool(lesson_row["content_te"] and str(lesson_row["content_te"]).strip()),
    )

    return (
        jsonify(
            {
                "status": "success",
                "lesson": {
                    "id": lesson_row["id"],
                    "lesson_code": lesson_row["lesson_code"],
                    "title": lesson_row["title"],
                    "telugu_title": lesson_row["telugu_title"],
                    "subject": lesson_row["subject"],
                    "class": lesson_row["grade"],
                    "language": language,
                    "content_available": content_available,
                    "summary": lesson_row["summary"],
                    "content_en": lesson_row["content_en"],
                    "content_te": lesson_row["content_te"],
                    "version": lesson_row["version"],
                    "created_at": lesson_row["created_at"],
                    "updated_at": lesson_row["updated_at"],
                    "quiz": quiz_payload,
                },
            }
        ),
        200,
    )
