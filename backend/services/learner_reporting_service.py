"""Round 7 Evidence-Backed Learner Reporting Service."""

from datetime import datetime, timezone
from services.learner_evidence_service import query_learner_evidence
from services.learner_timeline_service import (
    get_learner_progress_summary,
    get_topic_learning_history,
)
from services.learning_reports_service import export_rows_to_csv

ACTIVITY_REPORT_CSV_FIELDS = [
    "evidence_id",
    "evidence_type",
    "source_table",
    "occurred_at",
    "subject",
    "topic",
    "status",
    "score_percent",
    "duration_minutes",
    "summary",
]


def _utc_now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def build_learner_activity_report(
    db_path,
    student_id,
    *,
    page=1,
    limit=50,
    subject=None,
    start_date=None,
    end_date=None,
):
    """Build a paginated, evidence-backed student learning activity report."""
    evidence_page = query_learner_evidence(
        db_path,
        student_id,
        page=page,
        limit=limit,
        subject=subject,
        start_date=start_date,
        end_date=end_date,
        sort_order="desc",
        include_recommendations=False,
    )
    summary = get_learner_progress_summary(
        db_path,
        student_id,
        start_date=start_date,
        end_date=end_date,
        include_recommendations=True,
    )
    return {
        "report_type": "learner_activity_report",
        "generated_at": _utc_now_iso(),
        "student_id": student_id,
        "filters": evidence_page["filters"],
        "summary": summary,
        "pagination": evidence_page["pagination"],
        "records": evidence_page["evidence"],
    }


def build_assessment_history_report(
    db_path,
    student_id,
    *,
    page=1,
    limit=50,
    subject=None,
    start_date=None,
    end_date=None,
):
    """Build an assessment history report without exposing quiz answer keys."""
    attempts_page = query_learner_evidence(
        db_path,
        student_id,
        page=page,
        limit=limit,
        evidence_type="quiz_attempt",
        subject=subject,
        start_date=start_date,
        end_date=end_date,
        sort_order="desc",
        include_recommendations=False,
    )
    return {
        "report_type": "assessment_history_report",
        "generated_at": _utc_now_iso(),
        "student_id": student_id,
        "filters": attempts_page["filters"],
        "pagination": attempts_page["pagination"],
        "assessments": attempts_page["evidence"],
    }


def build_topic_progress_report(
    db_path,
    student_id,
    *,
    subject=None,
    start_date=None,
    end_date=None,
):
    """Build a topic-level progress and historical delta report."""
    topic_history = get_topic_learning_history(
        db_path,
        student_id,
        subject=subject,
        start_date=start_date,
        end_date=end_date,
    )
    return {
        "report_type": "topic_progress_report",
        "generated_at": _utc_now_iso(),
        **topic_history,
    }


def export_learner_activity_report_csv(report_payload, max_rows=None):
    """Render formula-safe CSV export for a learner activity report."""
    rows = report_payload.get("records", [])
    return export_rows_to_csv(rows, ACTIVITY_REPORT_CSV_FIELDS, max_rows=max_rows)
