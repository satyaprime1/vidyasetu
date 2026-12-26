"""Lesson retrieval routes for VidyaSetu."""

import json
import sqlite3
from flask import Blueprint, current_app, jsonify, request
from database import get_db_connection
from services.validation import error_response, parse_positive_int

lessons_bp = Blueprint("lessons", __name__, url_prefix="/api")

ALLOWED_LIST_PARAMS = {"subject", "class", "grade"}


def _derive_language_info(content_en, content_te):
    has_en = bool(content_en and str(content_en).strip())
    has_te = bool(content_te and str(content_te).strip())
    if has_en and has_te:
        language = "bilingual"
    elif has_te:
        language = "te"
    else:
        language = "en"
    return language, {"en": has_en, "te": has_te}


@lessons_bp.route("/lessons", methods=["GET"])
def list_lessons():
    """Return lessons from SQLite with optional subject and class filtering."""
    unexpected_params = set(request.args.keys()) - ALLOWED_LIST_PARAMS
    if unexpected_params:
        return error_response(
            f"Unsupported query parameter(s): {', '.join(sorted(unexpected_params))}",
            400,
        )

    subject = request.args.get("subject")
    class_filter = request.args.get("class")
    grade_filter = request.args.get("grade")

    if class_filter is not None and grade_filter is not None and class_filter.strip() != grade_filter.strip():
        return error_response(
            "Conflicting 'class' and 'grade' query parameters provided",
            400,
        )

    effective_class = class_filter if class_filter is not None else grade_filter

    if subject is not None and not subject.strip():
        return error_response("'subject' query parameter cannot be empty", 400)
    if effective_class is not None and not effective_class.strip():
        return error_response("'class' query parameter cannot be empty", 400)

    query = (
        "SELECT id, lesson_code, subject, grade, title, telugu_title, summary, "
        "content_en, content_te, version FROM lessons WHERE 1=1"
    )
    params = []

    if subject is not None:
        query += " AND LOWER(subject) = LOWER(?)"
        params.append(subject.strip())
    if effective_class is not None:
        query += " AND LOWER(grade) = LOWER(?)"
        params.append(effective_class.strip())

    query += " ORDER BY id ASC;"

    try:
        conn = get_db_connection(current_app.config.get("DATABASE_PATH"))
        try:
            rows = conn.execute(query, params).fetchall()
        finally:
            conn.close()
    except sqlite3.Error as exc:
        return error_response(f"Database error while fetching lessons: {exc}", 500)

    lessons = []
    for row in rows:
        language, content_available = _derive_language_info(
            row["content_en"], row["content_te"]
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

    return jsonify({"status": "success", "lessons": lessons}), 200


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
        lesson_row["content_en"], lesson_row["content_te"]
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
