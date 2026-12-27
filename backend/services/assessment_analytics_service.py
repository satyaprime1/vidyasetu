"""Deterministic Assessment Analytics service (aggregate only, no student PII)."""

from database import db_session
from services.question_bank_service import AssessmentDomainError


def get_assessment_analytics(db_path, assessment_id):
    """Compute aggregate participation, evaluation, and score statistics for an assessment."""
    with db_session(db_path) as conn:
        assessment = conn.execute("SELECT * FROM assessments WHERE id = ?;", (assessment_id,)).fetchone()
        if not assessment:
            raise AssessmentDomainError("Assessment not found", 404, "assessment_not_found")

        attempts = conn.execute(
            "SELECT status, awarded_marks, percentage FROM assessment_attempts WHERE assessment_id = ?;",
            (assessment_id,),
        ).fetchall()

        pending_eval_answers = conn.execute(
            """
            SELECT COUNT(*) AS cnt
            FROM assessment_answers aa
            JOIN assessment_attempts at ON at.id = aa.attempt_id
            WHERE at.assessment_id = ? AND aa.evaluation_status IN ('pending_evaluation', 'requires_review');
            """,
            (assessment_id,),
        ).fetchone()["cnt"]

    total_attempts = len(attempts)
    submitted_count = sum(1 for a in attempts if a["status"] != "in_progress")
    evaluated_rows = [
        a for a in attempts if a["status"] in ("evaluated", "published") and a["awarded_marks"] is not None
    ]
    avg_marks = (
        round(sum(float(a["awarded_marks"]) for a in evaluated_rows) / len(evaluated_rows), 2)
        if evaluated_rows
        else None
    )
    avg_pct = (
        round(sum(float(a["percentage"]) for a in evaluated_rows if a["percentage"] is not None) / len(evaluated_rows), 2)
        if evaluated_rows
        else None
    )

    return {
        "assessment_id": assessment_id,
        "title": assessment["title"],
        "status": assessment["status"],
        "max_marks": assessment["max_marks"],
        "participation_totals": total_attempts,
        "submission_totals": submitted_count,
        "evaluation_completion_totals": len(evaluated_rows),
        "pending_evaluation_answers": int(pending_eval_answers),
        "average_marks": avg_marks,
        "average_percentage": avg_pct,
    }
