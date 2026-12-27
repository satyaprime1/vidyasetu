"""Server-graded quiz management, submission, and history routes."""

import json
import sqlite3
import uuid
from flask import Blueprint, current_app, jsonify, request
from database import get_db_connection
from services.authorization import (
    is_auth_required,
    require_admin_or_internal_service,
    require_auth,
    resolve_authorized_student_id,
)
from services.learning_insights_service import invalidate_insights_cache
from services.quiz_service import (
    fetch_quiz_attempt_history,
    persist_generated_quiz,
    validate_generated_quiz_payload,
)
from services.rate_limiter import rate_limiter
from services.validation import (
    error_response,
    parse_json_body,
    parse_positive_int,
    require_non_empty_str,
)

quiz_bp = Blueprint("quiz", __name__, url_prefix="/api")


def _build_feedback(percentage):
    if percentage >= 80.0:
        return "Excellent mastery! Keep up the great work."
    if percentage >= 60.0:
        return "Good effort! Review any missed concepts to strengthen your understanding."
    return "Needs revision. Revisit the lesson and try the quiz again."


def _normalize_answers(raw_answers):
    """Normalize dict or list answer submissions into {int(question_id): str(option)}."""
    normalized = {}
    if isinstance(raw_answers, dict):
        if not raw_answers:
            return None, "'answers' cannot be empty"
        for q_id_raw, selected in raw_answers.items():
            q_id, err = parse_positive_int(q_id_raw, "question_id")
            if err:
                return None, err
            if not isinstance(selected, str) or not selected.strip():
                return None, f"Answer for question {q_id} must be a non-empty string"
            normalized[q_id] = selected.strip()
        return normalized, None

    if isinstance(raw_answers, list):
        if not raw_answers:
            return None, "'answers' cannot be empty"
        for item in raw_answers:
            if not isinstance(item, dict):
                return None, "Each item in 'answers' list must be an object"
            q_id, err = parse_positive_int(item.get("question_id"), "question_id")
            if err:
                return None, err
            if q_id in normalized:
                return None, f"Duplicate answer submitted for question {q_id}"
            selected = item.get("selected_option")
            if not isinstance(selected, str) or not selected.strip():
                return None, f"'selected_option' for question {q_id} must be a non-empty string"
            normalized[q_id] = selected.strip()
        return normalized, None

    return None, "'answers' must be an object mapping question_id to option or a list of answer objects"


@quiz_bp.route("/quiz/generate", methods=["POST"])
@require_admin_or_internal_service()
def store_generated_quiz():
    """Validate and persist AI-generated quiz questions for a lesson."""
    data, err_resp = parse_json_body()
    if err_resp:
        return err_resp

    validated, err = validate_generated_quiz_payload(data)
    if err:
        return error_response(err, 400)

    try:
        conn = get_db_connection(current_app.config.get("DATABASE_PATH"))
        try:
            with conn:
                quiz_payload, not_found_err = persist_generated_quiz(conn, validated)
                if not_found_err:
                    return error_response(not_found_err, 404)
        finally:
            conn.close()
    except sqlite3.Error:
        return error_response("Database error while saving generated quiz", 500)

    return jsonify({"status": "success", "quiz": quiz_payload}), 201


@quiz_bp.route("/quiz/attempts", methods=["GET"])
@require_auth()
def get_quiz_attempts():
    """Return student quiz attempt history and topic-wise results."""
    raw_student_id = request.args.get("student_id")
    if raw_student_id is not None:
        if not isinstance(raw_student_id, str) or not raw_student_id.strip():
            return error_response("'student_id' query parameter is required", 400)
        raw_student_id = raw_student_id.strip()
    elif not is_auth_required():
        return error_response("'student_id' query parameter is required", 400)

    student_id, auth_err = resolve_authorized_student_id(raw_student_id)
    if auth_err:
        return auth_err

    lesson_id = None
    raw_lesson_id = request.args.get("lesson_id")
    if raw_lesson_id is not None:
        lesson_id, err = parse_positive_int(raw_lesson_id, "lesson_id")
        if err:
            return error_response(err, 400)

    try:
        conn = get_db_connection(current_app.config.get("DATABASE_PATH"))
        try:
            history = fetch_quiz_attempt_history(conn, student_id, lesson_id)
        finally:
            conn.close()
    except sqlite3.Error:
        return error_response("Database error while fetching quiz attempts", 500)

    return (
        jsonify(
            {
                "status": "success",
                "student_id": student_id,
                **history,
            }
        ),
        200,
    )


@quiz_bp.route("/quiz/submit", methods=["POST"])
@require_auth()
def submit_quiz():
    """Validate answers, grade quiz on the server, persist attempt and responses."""
    data, err_resp = parse_json_body()
    if err_resp:
        return err_resp

    raw_student_id = data.get("student_id")
    if raw_student_id is not None:
        raw_student_id, err = require_non_empty_str(data, "student_id")
        if err:
            return error_response(err, 400)
    elif not is_auth_required():
        return error_response("'student_id' must be a non-empty string", 400)

    student_id, auth_err = resolve_authorized_student_id(raw_student_id)
    if auth_err:
        return auth_err

    if current_app.config.get("RATE_LIMIT_ENABLED", True):
        limit = int(current_app.config.get("QUIZ_RATE_LIMIT_PER_MINUTE", 60))
        allowed, retry_after = rate_limiter.check(f"quiz:{student_id}", limit)
        if not allowed:
            resp, code = error_response(
                "Too many quiz submissions; please retry shortly", 429
            )
            resp.headers["Retry-After"] = str(retry_after)
            return resp, code

    quiz_id, err = parse_positive_int(data.get("quiz_id"), "quiz_id")
    if err:
        return error_response(err, 400)

    submitted_answers, err = _normalize_answers(data.get("answers"))
    if err:
        return error_response(err, 400)

    sync_event_id = data.get("sync_event_id")
    if sync_event_id is not None:
        if not isinstance(sync_event_id, str) or not sync_event_id.strip():
            return error_response("'sync_event_id' must be a non-empty string", 400)
        sync_event_id = sync_event_id.strip()
    else:
        sync_event_id = f"quiz_{uuid.uuid4().hex}"

    try:
        conn = get_db_connection(current_app.config.get("DATABASE_PATH"))
        try:
            with conn:
                quiz_row = conn.execute(
                    "SELECT id, lesson_id, title FROM quizzes WHERE id = ?;",
                    (quiz_id,),
                ).fetchone()
                if quiz_row is None:
                    return error_response("Quiz not found", 404)

                question_rows = conn.execute(
                    "SELECT id, options_json, correct_option, explanation "
                    "FROM quiz_questions WHERE quiz_id = ? ORDER BY id ASC;",
                    (quiz_id,),
                ).fetchall()
                if not question_rows:
                    return error_response("Quiz has no configured questions", 400)

                questions_by_id = {row["id"]: row for row in question_rows}

                unknown_q_ids = set(submitted_answers.keys()) - set(questions_by_id.keys())
                if unknown_q_ids:
                    return error_response(
                        f"Invalid question_id(s) for quiz {quiz_id}: {sorted(unknown_q_ids)}",
                        400,
                    )

                missing_q_ids = set(questions_by_id.keys()) - set(submitted_answers.keys())
                if missing_q_ids:
                    return error_response(
                        f"Missing answer(s) for question_id(s): {sorted(missing_q_ids)}",
                        400,
                    )

                existing_attempt = conn.execute(
                    "SELECT id, student_id, score, total_questions FROM quiz_attempts WHERE sync_event_id = ?;",
                    (sync_event_id,),
                ).fetchone()
                if existing_attempt is not None:
                    if existing_attempt["student_id"] != student_id:
                        return error_response(
                            "sync_event_id belongs to another student", 409
                        )
                    percentage = round(
                        (existing_attempt["score"] * 100.0) / existing_attempt["total_questions"],
                        2,
                    )
                    return (
                        jsonify(
                            {
                                "status": "success",
                                "duplicate_submission": True,
                                "attempt": {
                                    "attempt_id": existing_attempt["id"],
                                    "quiz_id": quiz_id,
                                    "lesson_id": quiz_row["lesson_id"],
                                    "student_id": student_id,
                                    "score": existing_attempt["score"],
                                    "total_questions": existing_attempt["total_questions"],
                                    "correct_count": existing_attempt["score"],
                                    "incorrect_count": existing_attempt["total_questions"] - existing_attempt["score"],
                                    "percentage": percentage,
                                    "feedback": _build_feedback(percentage),
                                    "sync_event_id": sync_event_id,
                                },
                            }
                        ),
                        200,
                    )

                score = 0
                results = []
                response_rows = []
                for q_id, q_row in questions_by_id.items():
                    valid_options = json.loads(q_row["options_json"])
                    chosen = submitted_answers[q_id]
                    if chosen not in valid_options:
                        return error_response(
                            f"Selected option '{chosen}' is not valid for question {q_id}",
                            400,
                        )
                    is_correct = chosen == q_row["correct_option"]
                    if is_correct:
                        score += 1
                    results.append(
                        {
                            "question_id": q_id,
                            "is_correct": is_correct,
                            "explanation": q_row["explanation"],
                        }
                    )
                    response_rows.append((q_id, chosen, 1 if is_correct else 0))

                total_questions = len(questions_by_id)
                percentage = round((score * 100.0) / total_questions, 2)

                cursor = conn.execute(
                    """
                    INSERT INTO quiz_attempts (
                        student_id, lesson_id, quiz_id, score, total_questions,
                        answers_json, sync_event_id
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        student_id,
                        quiz_row["lesson_id"],
                        quiz_id,
                        score,
                        total_questions,
                        json.dumps(submitted_answers),
                        sync_event_id,
                    ),
                )
                attempt_id = cursor.lastrowid

                conn.executemany(
                    """
                    INSERT INTO quiz_responses (attempt_id, question_id, selected_option, is_correct)
                    VALUES (?, ?, ?, ?);
                    """,
                    [(attempt_id, q_id, chosen, corr) for q_id, chosen, corr in response_rows],
                )
        finally:
            conn.close()
    except sqlite3.Error:
        return error_response("Database error while grading quiz", 500)

    invalidate_insights_cache(student_id)
    return (
        jsonify(
            {
                "status": "success",
                "duplicate_submission": False,
                "attempt": {
                    "attempt_id": attempt_id,
                    "quiz_id": quiz_id,
                    "lesson_id": quiz_row["lesson_id"],
                    "student_id": student_id,
                    "score": score,
                    "total_questions": total_questions,
                    "correct_count": score,
                    "incorrect_count": total_questions - score,
                    "percentage": percentage,
                    "feedback": _build_feedback(percentage),
                    "results": results,
                    "sync_event_id": sync_event_id,
                },
            }
        ),
        201,
    )
