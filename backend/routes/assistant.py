"""AI Assistant backend interface route with resilience, rate limits, and circuit breaker."""

import concurrent.futures
import inspect
import sqlite3
import threading
from flask import Blueprint, current_app, jsonify, request
from database import get_db_connection
from services.ai_context_service import build_authorized_ai_context
from services.ai_provider import ai_circuit_breaker, get_assistant_provider
from services.authorization import (
    authenticate_request,
    has_valid_internal_service_key,
    is_auth_required,
    require_auth,
    resolve_authorized_student_id,
)
from services.rate_limiter import rate_limiter
from services.validation import (
    error_response,
    parse_json_body,
    parse_positive_int,
    require_non_empty_str,
)

assistant_bp = Blueprint("assistant", __name__, url_prefix="/api")

SUPPORTED_LANGUAGES = {"en", "te", "bilingual"}
_SEMAPHORE_LOCK = threading.Lock()
_CONCURRENCY_LIMIT = None
_CONCURRENCY_SEM = None


def _get_concurrency_semaphore(max_concurrent):
    """Return a BoundedSemaphore matching the configured concurrency limit."""
    global _CONCURRENCY_LIMIT, _CONCURRENCY_SEM
    with _SEMAPHORE_LOCK:
        if _CONCURRENCY_SEM is None or _CONCURRENCY_LIMIT != max_concurrent:
            _CONCURRENCY_LIMIT = max_concurrent
            _CONCURRENCY_SEM = threading.BoundedSemaphore(max_concurrent)
        return _CONCURRENCY_SEM


def _invoke_provider_with_timeout(
    provider, question, language, lesson_context, subject_context, timeout_seconds
):
    """Call provider.generate_answer cleanly with backward-compatible signature and timeout."""
    sig = inspect.signature(provider.generate_answer)
    kwargs = {"question": question, "language": language, "lesson_context": lesson_context}
    if "subject_context" in sig.parameters:
        kwargs["subject_context"] = subject_context
    if "timeout" in sig.parameters:
        kwargs["timeout"] = timeout_seconds

    executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
    future = executor.submit(provider.generate_answer, **kwargs)
    try:
        return future.result(timeout=timeout_seconds)
    finally:
        executor.shutdown(wait=False, cancel_futures=True)


@assistant_bp.route("/assistant", methods=["POST"])
@require_auth()
def ask_assistant():
    """Validate AI assistant request and delegate to registered AI provider safely."""
    data, err_resp = parse_json_body()
    if err_resp:
        return err_resp

    raw_student_id = data.get("student_id")
    if raw_student_id is not None and (
        not isinstance(raw_student_id, str) or not raw_student_id.strip()
    ):
        return error_response("'student_id' must be a non-empty string", 400)
    auth_student_id, auth_err = resolve_authorized_student_id(
        raw_student_id.strip() if isinstance(raw_student_id, str) else None
    )
    if auth_err:
        return auth_err

    question, err = require_non_empty_str(data, "question")
    if err:
        return error_response(err, 400)

    raw_language = data.get("language", data.get("preferred_language", "bilingual"))
    if not isinstance(raw_language, str) or raw_language.strip() not in SUPPORTED_LANGUAGES:
        return error_response(
            "'language' must be one of: en, te, bilingual", 400
        )
    language = raw_language.strip()

    if current_app.config.get("RATE_LIMIT_ENABLED", True):
        rate_key = f"ai:{auth_student_id or request.remote_addr or 'anon'}"
        limit = int(current_app.config.get("AI_RATE_LIMIT_PER_MINUTE", 30))
        allowed, retry_after = rate_limiter.check(rate_key, limit)
        if not allowed:
            resp, code = error_response(
                "Too many assistant requests; please retry shortly", 429
            )
            resp.headers["Retry-After"] = str(retry_after)
            return resp, code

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

    if ai_circuit_breaker.is_open():
        return (
            jsonify(
                {
                    "status": "unavailable",
                    "answer": None,
                    "language": language,
                    "source": provider.provider_name,
                    "error": {
                        "code": "AI_CIRCUIT_OPEN",
                        "message": "AI assistant temporarily paused after repeated failures.",
                    },
                }
            ),
            503,
        )

    max_concurrent = max(1, int(current_app.config.get("AI_MAX_CONCURRENT_REQUESTS", 4)))
    sem = _get_concurrency_semaphore(max_concurrent)
    if not sem.acquire(blocking=False):
        return (
            jsonify(
                {
                    "status": "unavailable",
                    "answer": None,
                    "language": language,
                    "source": provider.provider_name,
                    "error": {
                        "code": "AI_BUSY",
                        "message": "AI assistant is handling maximum concurrent requests.",
                    },
                }
            ),
            503,
        )

    timeout_seconds = float(
        current_app.config.get("AI_PROVIDER_TIMEOUT_SECONDS", 15.0)
    )
    max_retries = max(0, int(current_app.config.get("AI_MAX_RETRIES", 1)))
    cb_threshold = max(1, int(current_app.config.get("AI_CIRCUIT_BREAKER_THRESHOLD", 3)))
    cb_cooldown = float(
        current_app.config.get("AI_CIRCUIT_BREAKER_COOLDOWN_SECONDS", 30.0)
    )

    try:
        result = None
        last_conn_err = None
        for attempt in range(max_retries + 1):
            try:
                result = _invoke_provider_with_timeout(
                    provider,
                    question,
                    language,
                    lesson_context,
                    subject_context,
                    timeout_seconds,
                )
                last_conn_err = None
                break
            except ConnectionError as exc:
                last_conn_err = exc
                if attempt < max_retries:
                    continue
                ai_circuit_breaker.record_failure(cb_threshold, cb_cooldown)
                current_app.logger.warning(
                    "AI provider '%s' connection failure after %d attempt(s)",
                    provider.provider_name,
                    attempt + 1,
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
            except concurrent.futures.TimeoutError:
                ai_circuit_breaker.record_failure(cb_threshold, cb_cooldown)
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
            except Exception:
                ai_circuit_breaker.record_failure(cb_threshold, cb_cooldown)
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

        if last_conn_err is not None:
            ai_circuit_breaker.record_failure(cb_threshold, cb_cooldown)
            return error_response("Unable to reach AI assistant provider.", 502)

        if (
            not isinstance(result, dict)
            or not isinstance(result.get("answer"), str)
            or not result["answer"].strip()
        ):
            ai_circuit_breaker.record_failure(cb_threshold, cb_cooldown)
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

        ai_circuit_breaker.record_success()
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
    finally:
        sem.release()


@assistant_bp.route("/assistant/context/<student_id>", methods=["GET"])
def get_assistant_student_context(student_id):
    """Return authorized, sanitized student learning context for AI integration."""
    if not isinstance(student_id, str) or not student_id.strip():
        return error_response("'student_id' must be a non-empty string", 400)
    target_sid = student_id.strip()

    if is_auth_required() and not has_valid_internal_service_key():
        _acc, err_resp = authenticate_request()
        if err_resp:
            return err_resp
        target_sid, auth_err = resolve_authorized_student_id(target_sid)
        if auth_err:
            return auth_err

    lesson_id = None
    if request.args.get("lesson_id") is not None:
        lesson_id, err = parse_positive_int(request.args.get("lesson_id"), "lesson_id")
        if err:
            return error_response(err, 400)

    threshold = float(current_app.config.get("REVISION_SCORE_THRESHOLD", 60.0))
    try:
        context = build_authorized_ai_context(
            current_app.config.get("DATABASE_PATH"),
            target_sid,
            lesson_id=lesson_id,
            revision_threshold=threshold,
        )
    except sqlite3.Error:
        return error_response("Database error while building AI learning context", 500)

    return jsonify({"status": "success", "context": context}), 200
