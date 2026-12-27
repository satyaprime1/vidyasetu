"""Examination Attempt Lifecycle service with offline draft sync and idempotency."""

from database import db_session, db_transaction
from services.answer_evaluation_service import auto_evaluate_objective_answers
from services.question_bank_service import AssessmentDomainError, utc_now_iso


def _serialize_attempt(row):
    return {
        "id": row["id"],
        "assessment_id": row["assessment_id"],
        "assessment_version": row["assessment_version"],
        "student_id": row["student_id"],
        "attempt_number": row["attempt_number"],
        "status": row["status"],
        "started_at": row["started_at"],
        "submitted_at": row["submitted_at"],
        "published_at": row["published_at"],
        "awarded_marks": row["awarded_marks"],
        "max_marks": row["max_marks"],
        "percentage": row["percentage"],
        "sync_event_id": row["sync_event_id"],
    }


def start_or_resume_attempt(db_path, assessment_id, student_id, sync_event_id=None):
    """Start a new attempt or resume an active in-progress attempt."""
    now_iso = utc_now_iso()
    cleaned_sync = sync_event_id.strip() if isinstance(sync_event_id, str) and sync_event_id.strip() else None

    with db_transaction(db_path, immediate=True) as conn:
        if cleaned_sync:
            existing_sync = conn.execute(
                "SELECT * FROM assessment_attempts WHERE sync_event_id = ?;",
                (cleaned_sync,),
            ).fetchone()
            if existing_sync:
                if existing_sync["student_id"] != student_id:
                    raise AssessmentDomainError("Forbidden: sync_event_id belongs to another student", 403, "forbidden")
                return _serialize_attempt(existing_sync), False

        assessment = conn.execute("SELECT * FROM assessments WHERE id = ?;", (assessment_id,)).fetchone()
        if not assessment:
            raise AssessmentDomainError("Assessment not found", 404, "assessment_not_found")
        if assessment["status"] not in ("published", "active"):
            raise AssessmentDomainError("Assessment is not open for attempts", 403, "assessment_unavailable")
        if assessment["available_from"] and now_iso < assessment["available_from"]:
            raise AssessmentDomainError("Assessment availability window has not started", 403, "before_window")
        if assessment["available_until"] and now_iso > assessment["available_until"]:
            raise AssessmentDomainError("Assessment availability window has closed", 403, "after_window")

        active = conn.execute(
            """
            SELECT * FROM assessment_attempts
            WHERE assessment_id = ? AND student_id = ? AND status = 'in_progress'
            ORDER BY attempt_number DESC LIMIT 1;
            """,
            (assessment_id, student_id),
        ).fetchone()
        if active:
            return _serialize_attempt(active), False

        count_row = conn.execute(
            "SELECT COUNT(*) AS cnt FROM assessment_attempts WHERE assessment_id = ? AND student_id = ?;",
            (assessment_id, student_id),
        ).fetchone()
        if count_row["cnt"] >= assessment["attempt_limit"]:
            raise AssessmentDomainError(
                f"Attempt limit ({assessment['attempt_limit']}) reached for this assessment",
                409,
                "attempt_limit_reached",
            )

        next_num = count_row["cnt"] + 1
        cur = conn.execute(
            """
            INSERT INTO assessment_attempts (
                assessment_id, assessment_version, student_id, attempt_number,
                status, started_at, max_marks, sync_event_id, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, 'in_progress', ?, ?, ?, ?, ?);
            """,
            (
                assessment_id,
                assessment["version"],
                student_id,
                next_num,
                now_iso,
                assessment["max_marks"],
                cleaned_sync,
                now_iso,
                now_iso,
            ),
        )
        created = conn.execute("SELECT * FROM assessment_attempts WHERE id = ?;", (cur.lastrowid,)).fetchone()
        return _serialize_attempt(created), True


def save_attempt_answers(db_path, attempt_id, student_id, answers, sync_event_id=None, is_admin=False):
    """Save or update draft answers on an in-progress attempt safely."""
    if not isinstance(answers, list) or not answers:
        raise AssessmentDomainError("'answers' must be a non-empty list", 400, "invalid_answers")

    now_iso = utc_now_iso()
    cleaned_sync = sync_event_id.strip() if isinstance(sync_event_id, str) and sync_event_id.strip() else None

    with db_transaction(db_path, immediate=True) as conn:
        attempt = conn.execute("SELECT * FROM assessment_attempts WHERE id = ?;", (attempt_id,)).fetchone()
        if not attempt:
            raise AssessmentDomainError("Attempt not found", 404, "attempt_not_found")
        if not is_admin and attempt["student_id"] != student_id:
            raise AssessmentDomainError("Forbidden: cannot modify another student's attempt", 403, "forbidden")
        if attempt["status"] != "in_progress":
            raise AssessmentDomainError(
                "Conflict: cannot modify answers on an already submitted attempt",
                409,
                "attempt_already_submitted",
            )

        aq_marks = {
            r["question_id"]: int(r["marks"])
            for r in conn.execute(
                "SELECT question_id, marks FROM assessment_questions WHERE assessment_id = ?;",
                (attempt["assessment_id"],),
            ).fetchall()
        }

        saved_count = 0
        for item in answers:
            if not isinstance(item, dict):
                raise AssessmentDomainError("Each answer item must be an object", 400, "invalid_answers")
            q_id = item.get("question_id")
            ans_text = item.get("answer_text")
            if isinstance(q_id, bool) or not isinstance(q_id, int) or q_id not in aq_marks:
                raise AssessmentDomainError(f"Question {q_id} does not belong to this assessment", 400, "invalid_question_id")
            if not isinstance(ans_text, str) or not ans_text.strip():
                raise AssessmentDomainError(f"'answer_text' for question {q_id} must be non-empty", 400, "invalid_answer_text")

            item_sync = item.get("sync_event_id") or (f"{cleaned_sync}:{q_id}" if cleaned_sync else None)
            if item_sync:
                existing_ans_sync = conn.execute(
                    "SELECT id FROM assessment_answers WHERE sync_event_id = ?;",
                    (item_sync,),
                ).fetchone()
                if existing_ans_sync:
                    continue

            conn.execute(
                """
                INSERT INTO assessment_answers (
                    attempt_id, question_id, answer_text, max_marks,
                    evaluation_status, sync_event_id, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, 'pending_evaluation', ?, ?, ?)
                ON CONFLICT(attempt_id, question_id) DO UPDATE SET
                    answer_text = excluded.answer_text,
                    sync_event_id = COALESCE(excluded.sync_event_id, assessment_answers.sync_event_id),
                    updated_at = excluded.updated_at;
                """,
                (attempt_id, q_id, ans_text.strip(), aq_marks[q_id], item_sync, now_iso, now_iso),
            )
            saved_count += 1

        return {"attempt_id": attempt_id, "saved_count": saved_count}


def submit_attempt(db_path, attempt_id, student_id, is_admin=False):
    """Submit an in-progress attempt and run deterministic objective evaluation."""
    now_iso = utc_now_iso()
    with db_transaction(db_path, immediate=True) as conn:
        attempt = conn.execute("SELECT * FROM assessment_attempts WHERE id = ?;", (attempt_id,)).fetchone()
        if not attempt:
            raise AssessmentDomainError("Attempt not found", 404, "attempt_not_found")
        if not is_admin and attempt["student_id"] != student_id:
            raise AssessmentDomainError("Forbidden: cannot submit another student's attempt", 403, "forbidden")
        if attempt["status"] != "in_progress":
            return _serialize_attempt(attempt), True

        conn.execute(
            """
            UPDATE assessment_attempts
            SET status = 'submitted', submitted_at = ?, updated_at = ?
            WHERE id = ?;
            """,
            (now_iso, now_iso, attempt_id),
        )
        auto_evaluate_objective_answers(conn, attempt_id)
        updated = conn.execute("SELECT * FROM assessment_attempts WHERE id = ?;", (attempt_id,)).fetchone()
        return _serialize_attempt(updated), False
