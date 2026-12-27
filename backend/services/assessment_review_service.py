"""Auditable Assessment Review and Re-Evaluation service."""

from database import db_transaction
from services.answer_evaluation_service import recalculate_attempt_totals
from services.question_bank_service import AssessmentDomainError, utc_now_iso


def request_answer_review(db_path, attempt_id, student_id, data):
    """Create a student review request for a specific evaluated answer."""
    q_id = data.get("question_id")
    reason = data.get("reason")
    if isinstance(q_id, bool) or not isinstance(q_id, int) or q_id <= 0:
        raise AssessmentDomainError("'question_id' must be a positive integer", 400, "invalid_question_id")
    if not isinstance(reason, str) or not reason.strip():
        raise AssessmentDomainError("'reason' must be a non-empty string", 400, "invalid_reason")

    now_iso = utc_now_iso()
    with db_transaction(db_path, immediate=True) as conn:
        attempt = conn.execute("SELECT * FROM assessment_attempts WHERE id = ?;", (attempt_id,)).fetchone()
        if not attempt:
            raise AssessmentDomainError("Attempt not found", 404, "attempt_not_found")
        if attempt["student_id"] != student_id:
            raise AssessmentDomainError("Forbidden: cannot request review for another student's attempt", 403, "forbidden")
        if attempt["status"] not in ("evaluated", "published"):
            raise AssessmentDomainError("Reviews can only be requested on evaluated or published attempts", 409, "invalid_state")

        ans = conn.execute(
            "SELECT * FROM assessment_answers WHERE attempt_id = ? AND question_id = ?;",
            (attempt_id, q_id),
        ).fetchone()
        if not ans:
            raise AssessmentDomainError("Answer not found on attempt", 404, "answer_not_found")

        cur = conn.execute(
            """
            INSERT INTO assessment_reviews (
                attempt_id, question_id, student_id, reason, status, previous_marks, created_at
            )
            VALUES (?, ?, ?, ?, 'pending', ?, ?);
            """,
            (attempt_id, q_id, student_id, reason.strip(), ans["awarded_marks"], now_iso),
        )
        row = conn.execute("SELECT * FROM assessment_reviews WHERE id = ?;", (cur.lastrowid,)).fetchone()
        return dict(row)


def resolve_answer_review(db_path, review_id, reviewer_id, data):
    """Record an authorised staff review decision and preserve audit history."""
    decision = str(data.get("status", "")).strip().lower()
    if decision not in ("approved", "rejected"):
        raise AssessmentDomainError("'status' must be 'approved' or 'rejected'", 400, "invalid_status")

    now_iso = utc_now_iso()
    with db_transaction(db_path, immediate=True) as conn:
        review = conn.execute("SELECT * FROM assessment_reviews WHERE id = ?;", (review_id,)).fetchone()
        if not review:
            raise AssessmentDomainError("Review request not found", 404, "review_not_found")
        if review["status"] != "pending":
            raise AssessmentDomainError("Review request has already been resolved", 409, "already_resolved")

        ans = conn.execute(
            "SELECT * FROM assessment_answers WHERE attempt_id = ? AND question_id = ?;",
            (review["attempt_id"], review["question_id"]),
        ).fetchone()
        if not ans:
            raise AssessmentDomainError("Associated answer not found", 404, "answer_not_found")

        revised_marks = review["previous_marks"]
        if decision == "approved":
            rm = data.get("revised_marks")
            if isinstance(rm, bool) or not isinstance(rm, (int, float)) or rm < 0 or rm > ans["max_marks"]:
                raise AssessmentDomainError(
                    f"'revised_marks' must be between 0 and {ans['max_marks']}", 400, "invalid_marks"
                )
            revised_marks = float(rm)
            conn.execute(
                """
                UPDATE assessment_answers
                SET awarded_marks = ?, evaluation_status = 'finalised',
                    evaluator_id = ?, evaluated_at = ?, updated_at = ?
                WHERE id = ?;
                """,
                (revised_marks, reviewer_id, now_iso, now_iso, ans["id"]),
            )
            recalculate_attempt_totals(conn, review["attempt_id"])

        notes = data.get("decision_notes")
        conn.execute(
            """
            UPDATE assessment_reviews
            SET status = ?, revised_marks = ?, reviewer_id = ?,
                decision_notes = ?, resolved_at = ?
            WHERE id = ?;
            """,
            (
                decision,
                revised_marks,
                reviewer_id,
                notes.strip() if isinstance(notes, str) and notes.strip() else None,
                now_iso,
                review_id,
            ),
        )
        updated = conn.execute("SELECT * FROM assessment_reviews WHERE id = ?;", (review_id,)).fetchone()
        return dict(updated)
