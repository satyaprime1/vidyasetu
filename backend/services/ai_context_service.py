"""Authorized, sanitized learning context builder for Sai Harshini's AI module."""

from database import db_session
from services.learning_insights_service import (
    get_student_learning_overview,
    get_student_topic_performance,
)
from services.learning_risk_service import evaluate_student_learning_risk
from services.recommendation_service import generate_student_recommendations


def build_authorized_ai_context(
    db_path, student_id, lesson_id=None, revision_threshold=60.0
):
    """Assemble authorized student learning context without exposing PII or answer keys."""
    overview = get_student_learning_overview(
        db_path, student_id, activity_page=1, activity_limit=10
    )
    topics = get_student_topic_performance(db_path, student_id)
    risk = evaluate_student_learning_risk(db_path, student_id)

    lesson_context = None
    with db_session(db_path) as conn:
        if lesson_id is not None:
            row = conn.execute(
                "SELECT id, lesson_code, title, telugu_title, subject, grade, summary "
                "FROM lessons WHERE id = ?;",
                (lesson_id,),
            ).fetchone()
            if row is not None:
                lesson_context = dict(row)
        recommendations = generate_student_recommendations(
            conn, student_id, revision_threshold=revision_threshold
        )

    return {
        "student_id": student_id,
        "lesson_context": lesson_context,
        "lesson_summary": overview["lesson_summary"],
        "quiz_summary": overview["quiz_summary"],
        "topic_strengths": topics["strengths"],
        "topic_weaknesses": topics["weaknesses"],
        "topics": topics["topics"],
        "recommendations": recommendations.get("recommendations", []),
        "learning_risk": {
            "risk_level": risk["risk_level"],
            "insufficient_data": risk["insufficient_data"],
            "needs_support": risk["needs_support"],
            "indicators": risk["indicators"],
        },
        "recent_activity_items": overview["recent_activity"]["items"],
    }
