"""AI Assistant backend interface route for Sai Harshini's AI integration."""

import concurrent.futures
import inspect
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


def _invoke_provider_with_timeout(
    provider, question, language, lesson_context, subject_context, timeout_seconds
):
    """Call provider.generate_answer cleanly with backward-compatible signature and timeout."""
    sig = inspect.signature(provider.generate_answer)
    kwargs = {"question": question, "language": language, "lesson_context": lesson_context}
    if "subject_context" in sig.parameters:
        kwargs["subject_context"] = subject_context

    executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
    future = executor.submit(provider.generate_answer, **kwargs)
    try:
        return future.result(timeout=timeout_seconds)
    finally:
        executor.shutdown(wait=False, cancel_futures=True)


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

    subject_context = data.get("subject_context", data.get("subject"))
    if subject_context is not None and (
        not isinstance(subject_context, str) or not subject_context.strip()
    ):
        return error_response("'subject_context' must be a non-empty string", 400)
    if isinstance(subject_context, str):
        subject_context = subject_context.strip()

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
                if subject_context is None:
                    subject_context = lesson_row["subject"]
            finally:
                conn.close()
        except sqlite3.Error:
            return error_response(
                "Database error while loading lesson context", 500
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

    timeout_seconds = float(
        current_app.config.get("AI_PROVIDER_TIMEOUT_SECONDS", 15.0)
    )

    try:
        result = _invoke_provider_with_timeout(
            provider,
            question,
            language,
            lesson_context,
            subject_context,
            timeout_seconds,
        )
    except concurrent.futures.TimeoutError:
        current_app.logger.warning(
            "AI provider '%s' timed out after %.1fs",
            provider.provider_name,
            timeout_seconds,
        )
        return (
            jsonify(
                {
                    "status": "error",
                    "answer": None,
                    "language": language,
                    "source": provider.provider_name,
                    "error": {
                        "code": "AI_PROVIDER_TIMEOUT",
                        "message": "AI assistant provider timed out.",
                    },
                }
            ),
            504,
        )
    except (ConnectionError, TimeoutError):
        current_app.logger.warning(
            "AI provider '%s' connection failure", provider.provider_name
        )
        return (
            jsonify(
                {
                    "status": "error",
                    "answer": None,
                    "language": language,
                    "source": provider.provider_name,
                    "error": {
                        "code": "AI_PROVIDER_CONNECTION_ERROR",
                        "message": "Unable to reach AI assistant provider.",
                    },
                }
            ),
            502,
        )
    except Exception:
        current_app.logger.warning(
            "AI provider '%s' raised an unexpected error", provider.provider_name
        )
        return (
            jsonify(
                {
                    "status": "error",
                    "answer": None,
                    "language": language,
                    "source": provider.provider_name,
                    "error": {
                        "code": "AI_PROVIDER_ERROR",
                        "message": "AI assistant provider failed to process the request.",
                    },
                }
            ),
            502,
        )

    if (
        not isinstance(result, dict)
        or not isinstance(result.get("answer"), str)
        or not result["answer"].strip()
    ):
        return (
            jsonify(
                {
                    "status": "error",
                    "answer": None,
                    "language": language,
                    "source": provider.provider_name,
                    "error": {
                        "code": "AI_PROVIDER_INVALID_RESPONSE",
                        "message": "AI assistant provider returned a malformed response.",
                    },
                }
            ),
            502,
        )

    return (
        jsonify(
            {
                "status": "success",
                "answer": result["answer"].strip(),
                "language": result.get("language", language),
                "source": result.get("source", provider.provider_name),
                "error": None,
            }
        ),
        200,
    )
