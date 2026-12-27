"""Teacher-ready JSON and formula-safe CSV reporting service."""

import csv
import io
from config import Config
from services.learning_insights_service import (
    get_cohort_learning_overview,
    get_student_learning_overview,
    get_student_topic_performance,
)
from services.learning_risk_service import evaluate_student_learning_risk

_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def sanitize_csv_cell(value):
    """Neutralize spreadsheet formula injection and serialize safely."""
    if value is None:
        return ""
    text = str(value)
    if text and text[0] in _FORMULA_PREFIXES:
        return "'" + text
    return text


def export_rows_to_csv(rows, fieldnames, max_rows=None):
    """Render bounded, formula-safe CSV string from row dicts."""
    cap = int(max_rows if max_rows is not None else Config.CSV_EXPORT_MAX_ROWS)
    bounded = rows[:cap]
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(fieldnames)
    for row in bounded:
        writer.writerow([sanitize_csv_cell(row.get(col)) for col in fieldnames])
    return buf.getvalue()


def build_student_report(db_path, student_id, reference_date=None):
    """Build a teacher-ready JSON report for one student (no answer keys or secrets)."""
    overview = get_student_learning_overview(
        db_path, student_id, activity_limit=10, reference_date=reference_date
    )
    topics = get_student_topic_performance(db_path, student_id)
    risk = evaluate_student_learning_risk(
        db_path, student_id, reference_date=reference_date
    )
    return {
        "student_id": student_id,
        "lesson_summary": overview["lesson_summary"],
        "quiz_summary": overview["quiz_summary"],
        "activity_summary": overview["activity_summary"],
        "topics": topics["topics"],
        "risk": {
            "risk_level": risk["risk_level"],
            "risk_score": risk["risk_score"],
            "needs_support": risk["needs_support"],
            "indicators": risk["indicators"],
        },
    }


def build_cohort_report(db_path, limit=50, offset=0, reference_date=None):
    """Build a cohort progress + early-warning report for authorized admins."""
    cohort = get_cohort_learning_overview(db_path, limit=limit, offset=offset)
    enriched = []
    requiring_attention = []
    for item in cohort["students"]:
        risk = evaluate_student_learning_risk(
            db_path, item["student_id"], reference_date=reference_date
        )
        entry = {
            **item,
            "risk_level": risk["risk_level"],
            "risk_score": risk["risk_score"],
            "needs_support": risk["needs_support"],
        }
        enriched.append(entry)
        if risk["needs_support"]:
            requiring_attention.append(entry)

    return {
        "total_students": cohort["total_students"],
        "total_lessons": cohort["total_lessons"],
        "students": enriched,
        "students_requiring_attention": requiring_attention,
    }
