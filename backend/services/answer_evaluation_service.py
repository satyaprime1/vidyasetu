"""Extensible Answer Evaluation Engine (objective auto-grading + manual/AI contract)."""

import json
from services.question_bank_service import (
    OBJECTIVE_QUESTION_TYPES,
    AssessmentDomainError,
    utc_now_iso,
)
from database import db_transaction

VALID_EVALUATION_STATUSES = frozenset(
    {"pending_evaluation", "auto_evaluated", "manually_evaluated", "requires_review", "finalised"}
)
ALLOWED_EXTERNAL_EVAL_STATUSES = frozenset({"manually_evaluated", "requires_review", "finalised"})


def recalculate_attempt_totals(conn, attempt_id):
    """Recalculate awarded_marks, percentage, and attempt evaluation status."""
    attempt = conn.execute("SELECT * FROM assessment_attempts WHERE id = ?;", (attempt_id,)).fetchone()
    if not attempt:
        raise AssessmentDomainError("Attempt not found", 404, "attempt_not_found")

    aq_rows = conn.execute(
        "SELECT question_id, marks FROM assessment_questions WHERE assessment_id = ?;",
        (attempt["assessment_id"],),
    ).fetchall()
    max_marks = sum(int(r["marks"]) for r in aq_rows)

    ans_rows = conn.execute(
        "SELECT awarded_marks, evaluation_status FROM assessment_answers WHERE attempt_id = ?;",
        (attempt_id,),
    ).fetchall()

    if attempt["status"] == "in_progress":
        return

    pending_count = sum(
        1 for a in ans_rows if a["evaluation_status"] in ("pending_evaluation", "requires_review")
    )
    evaluated_rows = [a for a in ans_rows if a["awarded_marks"] is not None]
    awarded = round(sum(float(a["awarded_marks"]) for a in evaluated_rows), 2) if evaluated_rows else None

    if attempt["status"] == "published":
        new_status = "published"
    elif len(ans_rows) == 0:
        new_status = "submitted"
    elif pending_count == 0:
        new_status = "evaluated"
    elif evaluated_rows:
        new_status = "partially_evaluated"
    else:
        new_status = "submitted"

    pct = round((awarded / float(max_marks)) * 100.0, 2) if (awarded is not None and max_marks > 0) else None
    now_iso = utc_now_iso()
    conn.execute(
        """
        UPDATE assessment_attempts
        SET status = ?, awarded_marks = ?, max_marks = ?, percentage = ?, updated_at = ?
        WHERE id = ?;
        """,
        (new_status, awarded, max_marks, pct, now_iso, attempt_id),
    )


def auto_evaluate_objective_answers(conn, attempt_id):
    """Deterministically grade objective answers; leave subjective answers pending."""
    attempt = conn.execute("SELECT * FROM assessment_attempts WHERE id = ?;", (attempt_id,)).fetchone()
    if not attempt:
        raise AssessmentDomainError("Attempt not found", 404, "attempt_not_found")

    aq_map = {
        row["question_id"]: json.loads(row["question_snapshot_json"])
        for row in conn.execute(
            "SELECT question_id, question_snapshot_json FROM assessment_questions WHERE assessment_id = ?;",
            (attempt["assessment_id"],),
        ).fetchall()
    }
    ans_rows = conn.execute(
        "SELECT * FROM assessment_answers WHERE attempt_id = ?;",
        (attempt_id,),
    ).fetchall()

    now_iso = utc_now_iso()
    for ans in ans_rows:
        snap = aq_map.get(ans["question_id"])
        if not snap:
            continue
        q_type = snap.get("question_type", "mcq")
        max_m = int(snap.get("marks", ans["max_marks"]))
        if q_type in OBJECTIVE_QUESTION_TYPES:
            is_correct = ans["answer_text"].strip() == str(snap.get("correct_answer", "")).strip()
            awarded = float(max_m) if is_correct else 0.0
            conn.execute(
                """
                UPDATE assessment_answers
                SET awarded_marks = ?, max_marks = ?, evaluation_status = 'auto_evaluated',
                    evaluator_id = 'system_auto_grader', evaluated_at = ?, updated_at = ?
                WHERE id = ?;
                """,
                (awarded, max_m, now_iso, now_iso, ans["id"]),
            )
        else:
            conn.execute(
                """
                UPDATE assessment_answers
                SET awarded_marks = NULL, max_marks = ?, evaluation_status = 'pending_evaluation',
                    updated_at = ?
                WHERE id = ?;
                """,
                (max_m, now_iso, ans["id"]),
            )

    recalculate_attempt_totals(conn, attempt_id)


def submit_evaluations(db_path, attempt_id, evaluations, evaluator_id="staff"):
    """Validate and persist manual or AI-submitted evaluations for an attempt."""
    if not isinstance(evaluations, list) or not evaluations:
        raise AssessmentDomainError("'evaluations' must be a non-empty list", 400, "invalid_evaluations")

    now_iso = utc_now_iso()
    with db_transaction(db_path, immediate=True) as conn:
        attempt = conn.execute("SELECT * FROM assessment_attempts WHERE id = ?;", (attempt_id,)).fetchone()
        if not attempt:
            raise AssessmentDomainError("Attempt not found", 404, "attempt_not_found")
        if attempt["status"] == "in_progress":
            raise AssessmentDomainError("Cannot evaluate an unsubmitted attempt", 409, "attempt_in_progress")

        for item in evaluations:
            if not isinstance(item, dict):
                raise AssessmentDomainError("Each evaluation item must be an object", 400, "invalid_evaluations")
            q_id = item.get("question_id")
            if isinstance(q_id, bool) or not isinstance(q_id, int) or q_id <= 0:
                raise AssessmentDomainError("'question_id' must be a positive integer", 400, "invalid_question_id")

            ans = conn.execute(
                "SELECT * FROM assessment_answers WHERE attempt_id = ? AND question_id = ?;",
                (attempt_id, q_id),
            ).fetchone()
            if not ans:
                raise AssessmentDomainError(
                    f"Answer for question {q_id} not found on attempt {attempt_id}",
                    404,
                    "answer_not_found",
                )

            marks = item.get("awarded_marks")
            if isinstance(marks, bool) or not isinstance(marks, (int, float)) or marks < 0 or marks > ans["max_marks"]:
                raise AssessmentDomainError(
                    f"'awarded_marks' for question {q_id} must be between 0 and {ans['max_marks']}",
                    400,
                    "invalid_marks",
                )

            ev_status = str(item.get("evaluation_status", "manually_evaluated")).strip().lower()
            if ev_status not in ALLOWED_EXTERNAL_EVAL_STATUSES:
                raise AssessmentDomainError(
                    f"'evaluation_status' must be one of: {', '.join(sorted(ALLOWED_EXTERNAL_EVAL_STATUSES))}",
                    400,
                    "invalid_evaluation_status",
                )

            feedback = item.get("feedback")
            cleaned_fb = feedback.strip() if isinstance(feedback, str) and feedback.strip() else None
            conn.execute(
                """
                UPDATE assessment_answers
                SET awarded_marks = ?, evaluation_status = ?, evaluator_id = ?,
                    feedback = ?, evaluated_at = ?, updated_at = ?
                WHERE id = ?;
                """,
                (float(marks), ev_status, evaluator_id, cleaned_fb, now_iso, now_iso, ans["id"]),
            )

        recalculate_attempt_totals(conn, attempt_id)
        updated = conn.execute("SELECT * FROM assessment_attempts WHERE id = ?;", (attempt_id,)).fetchone()
        return {
            "attempt_id": updated["id"],
            "status": updated["status"],
            "awarded_marks": updated["awarded_marks"],
            "max_marks": updated["max_marks"],
            "percentage": updated["percentage"],
        }
