"""Assessment Result Calculation and Publication service."""

from database import db_session, db_transaction
from services.question_bank_service import AssessmentDomainError, utc_now_iso


def publish_attempt_result(db_path, attempt_id):
    """Publish a fully evaluated attempt result to the student."""
    now_iso = utc_now_iso()
    with db_transaction(db_path, immediate=True) as conn:
        attempt = conn.execute("SELECT * FROM assessment_attempts WHERE id = ?;", (attempt_id,)).fetchone()
        if not attempt:
            raise AssessmentDomainError("Attempt not found", 404, "attempt_not_found")
        if attempt["status"] == "in_progress":
            raise AssessmentDomainError("Cannot publish an unsubmitted attempt", 409, "attempt_in_progress")
        if attempt["status"] in ("submitted", "partially_evaluated"):
            raise AssessmentDomainError(
                "Cannot publish result while answers are still pending evaluation",
                409,
                "evaluation_incomplete",
            )
        if attempt["status"] == "published":
            return dict(attempt)

        conn.execute(
            """
            UPDATE assessment_attempts
            SET status = 'published', published_at = ?, updated_at = ?
            WHERE id = ?;
            """,
            (now_iso, now_iso, attempt_id),
        )
        updated = conn.execute("SELECT * FROM assessment_attempts WHERE id = ?;", (attempt_id,)).fetchone()
        return dict(updated)


def get_attempt_result(db_path, attempt_id, student_id, is_admin=False):
    """Retrieve attempt result; hide unpublished results and answer keys from students."""
    with db_session(db_path) as conn:
        attempt = conn.execute("SELECT * FROM assessment_attempts WHERE id = ?;", (attempt_id,)).fetchone()
        if not attempt:
            raise AssessmentDomainError("Attempt not found", 404, "attempt_not_found")
        if not is_admin and attempt["student_id"] != student_id:
            raise AssessmentDomainError("Forbidden: cannot access another student's result", 403, "forbidden")
        if not is_admin and attempt["status"] != "published":
            raise AssessmentDomainError(
                "Result has not been published yet",
                403,
                "result_unpublished",
            )

        answers = conn.execute(
            """
            SELECT question_id, answer_text, awarded_marks, max_marks,
                   evaluation_status, feedback, evaluated_at
            FROM assessment_answers
            WHERE attempt_id = ?
            ORDER BY id ASC;
            """,
            (attempt_id,),
        ).fetchall()

    return {
        "attempt_id": attempt["id"],
        "assessment_id": attempt["assessment_id"],
        "student_id": attempt["student_id"],
        "attempt_number": attempt["attempt_number"],
        "status": attempt["status"],
        "awarded_marks": attempt["awarded_marks"],
        "max_marks": attempt["max_marks"],
        "percentage": attempt["percentage"],
        "submitted_at": attempt["submitted_at"],
        "published_at": attempt["published_at"],
        "answers": [dict(a) for a in answers],
    }
