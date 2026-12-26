"""AI Assistant backend interface route for Sai Harshini's AI integration."""

import sqlite3
from flask import Blueprint, current_app, jsonify
from database import get_db_connection
from services.ai_provider import get_assistant_provider
from services.validation import (
    error_response,
    parse_json_body,
    parse_positive_int,
    require_non_empty_str,
)

assistant_bp = Blueprint("assistant", __name__, url_prefix="/api")

SUPPORTED_LANGUAGES = {"en", "te", "bilingual"}


@assistant_bp.route("/assistant", methods=["POST"])
def ask_assistant():
    """Validate AI assistant request and delegate to registered AI provider."""
    data, err_resp = parse_json_body()
    if err_resp:
        return err_resp

    question, err = require_non_empty_str(data, "question")
    if err:
        return error_response(err, 400)

    raw_language = data.get("language", data.get("preferred_language", "bilingual"))
    if not isinstance(raw_language, str) or raw_language.strip() not in SUPPORTED_LANGUAGES:
        return error_response(
            "'language' must be one of: en, te, bilingual", 400
        )
    language = raw_language.strip()

    lesson_context = None
    if data.get("lesson_id") is not None:
        lesson_id, err = parse_positive_int(data.get("lesson_id"), "lesson_id")
        if err:
            return error_response(err, 400)
        try:
            conn = get_db_connection(current_app.config.get("DATABASE_PATH"))
            try:
                lesson_row = conn.execute(
                    "SELECT id, title, telugu_title, subject, grade, summary "
                    "FROM lessons WHERE id = ?;",
                    (lesson_id,),
                ).fetchone()
                if lesson_row is None:
                    return error_response("Referenced lesson does not exist", 404)
                lesson_context = dict(lesson_row)
            finally:
                conn.close()
        except sqlite3.Error as exc:
            return error_response(
                f"Database error while loading lesson context: {exc}", 500
            )
    elif data.get("lesson_context") is not None:
        if not isinstance(data.get("lesson_context"), (str, dict)):
            return error_response("'lesson_context' must be a string or object", 400)
        lesson_context = data.get("lesson_context")

    provider = get_assistant_provider()
    if provider is None:
        return (
            jsonify(
                {
                    "status": "unavailable",
                    "answer": None,
                    "language": language,
                    "source": "none",
                    "error": {
                        "code": "AI_PROVIDER_UNAVAILABLE",
                        "message": "AI assistant provider is not connected yet.",
                    },
                }
            ),
            503,
        )

    try:
        result = provider.generate_answer(
            question=question,
            language=language,
            lesson_context=lesson_context,
        )
    except Exception as exc:
        return (
            jsonify(
                {
                    "status": "error",
                    "answer": None,
                    "language": language,
                    "source": provider.provider_name,
                    "error": {
                        "code": "AI_PROVIDER_ERROR",
                        "message": f"AI provider failed: {exc}",
                    },
                }
            ),
            502,
        )

    return (
        jsonify(
            {
                "status": "success",
                "answer": result.get("answer"),
                "language": result.get("language", language),
                "source": result.get("source", provider.provider_name),
                "error": None,
            }
        ),
        200,
    )
