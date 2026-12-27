"""Learning insights route derived from SQLite data."""

import sqlite3
from flask import Blueprint, current_app, g, jsonify, request
from database import get_db_connection
from services.authorization import is_auth_required, require_auth, resolve_authorized_student_id
from services.validation import error_response

insights_bp = Blueprint("insights", __name__, url_prefix="/api")


@insights_bp.route("/insights", methods=["GET"])
@require_auth()
def get_insights():
    """Calculate learning insights from stored lessons, progress, and quizzes."""
    raw_student_id = request.args.get("student_id")
    if raw_student_id is not None:
        if not isinstance(raw_student_id, str) or not raw_student_id.strip():
            return error_response("'student_id' query parameter is required", 400)
        raw_student_id = raw_student_id.strip()
    elif not is_auth_required() or getattr(g, "auth_account", {}).get("role") == "admin":
        return error_response("'student_id' query parameter is required", 400)

    student_id, auth_err = resolve_authorized_student_id(raw_student_id)
    if auth_err:
        return auth_err

    threshold = float(current_app.config.get("REVISION_SCORE_THRESHOLD", 60.0))

    try:
        conn = get_db_connection(current_app.config.get("DATABASE_PATH"))
        try:
            summary_row = conn.execute(
                """
                SELECT
                    (SELECT COUNT(*) FROM lessons) AS total_lessons,
                    (SELECT COUNT(*) FROM learning_progress
                     WHERE student_id = ? AND status = 'completed') AS completed_lessons,
                    COUNT(*) AS attempts_count,
                    COALESCE(AVG((score * 100.0) / total_questions), 0.0) AS avg_score
                FROM quiz_attempts
                WHERE student_id = ? AND total_questions > 0;
                """,
                (student_id, student_id),
            ).fetchone()

            total_lessons = summary_row["total_lessons"]
            completed_lessons = summary_row["completed_lessons"]
            quiz_attempts = summary_row["attempts_count"]
            average_quiz_score = (
                round(float(summary_row["avg_score"]), 2) if quiz_attempts > 0 else 0.0
            )

            low_quiz_rows = conn.execute(
                """
                SELECT l.id AS lesson_id, l.title, l.subject,
                       ROUND(AVG((qa.score * 100.0) / qa.total_questions), 2) AS avg_score
                FROM quiz_attempts qa
                JOIN lessons l ON l.id = qa.lesson_id
                WHERE qa.student_id = ? AND qa.total_questions > 0
                GROUP BY l.id, l.title, l.subject
                HAVING AVG((qa.score * 100.0) / qa.total_questions) < ?
                ORDER BY avg_score ASC, l.id ASC;
                """,
                (student_id, threshold),
            ).fetchall()

            revision_by_lesson = {}
            for row in low_quiz_rows:
                revision_by_lesson[row["lesson_id"]] = {
                    "lesson_id": row["lesson_id"],
                    "title": row["title"],
                    "subject": row["subject"],
                    "average_score": float(row["avg_score"]),
                    "reason": f"Average quiz score below {threshold}% threshold",
                }

            incomplete_rows = conn.execute(
                """
                SELECT l.id AS lesson_id, l.title, l.subject, lp.completion_percent
                FROM learning_progress lp
                JOIN lessons l ON l.id = lp.lesson_id
                WHERE lp.student_id = ?
                  AND lp.status = 'in_progress'
                  AND lp.completion_percent < ?
                ORDER BY lp.completion_percent ASC, l.id ASC;
                """,
                (student_id, threshold),
            ).fetchall()

            for row in incomplete_rows:
                if row["lesson_id"] not in revision_by_lesson:
                    revision_by_lesson[row["lesson_id"]] = {
                        "lesson_id": row["lesson_id"],
                        "title": row["title"],
                        "subject": row["subject"],
                        "average_score": None,
                        "reason": f"Lesson in progress ({row['completion_percent']}% complete)",
                    }
        finally:
            conn.close()
    except sqlite3.Error as exc:
        return error_response(f"Database error while computing insights: {exc}", 500)

    return (
        jsonify(
            {
                "status": "success",
                "student_id": student_id,
                "completed_lessons": completed_lessons,
                "total_lessons": total_lessons,
                "quiz_attempts": quiz_attempts,
                "average_quiz_score": average_quiz_score,
                "revision_threshold_percent": threshold,
                "topics_requiring_revision": list(revision_by_lesson.values()),
            }
        ),
        200,
    )
