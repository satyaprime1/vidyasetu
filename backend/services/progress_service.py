"""Student learning progress aggregation service."""

import math


def get_student_progress_overview(
    conn, student_id, activity_page=1, activity_limit=20
):
    """Build completed/pending lessons, quiz scores, topic performance, and paginated activity."""
    lesson_rows = conn.execute(
        """
        SELECT
            l.id AS lesson_id,
            l.lesson_code,
            l.title,
            l.subject,
            l.grade,
            COALESCE(lp.status, 'not_started') AS status,
            COALESCE(lp.completion_percent, 0) AS completion_percent,
            COALESCE(lp.revision_count, 0) AS revision_count,
            lp.last_accessed_at,
            lp.verified_quiz_attempt_id,
            CASE
                WHEN qa.id IS NOT NULL AND qa.total_questions > 0
                THEN ROUND((qa.score * 100.0) / qa.total_questions, 2)
                ELSE NULL
            END AS verified_quiz_score
        FROM lessons l
        LEFT JOIN learning_progress lp
            ON lp.lesson_id = l.id AND lp.student_id = ?
        LEFT JOIN quiz_attempts qa
            ON qa.id = lp.verified_quiz_attempt_id
        ORDER BY l.id ASC;
        """,
        (student_id,),
    ).fetchall()

    completed_lessons = []
    pending_lessons = []
    revision_activity = []
    subject_totals = {}

    for row in lesson_rows:
        subj = row["subject"]
        if subj not in subject_totals:
            subject_totals[subj] = {"total_lessons": 0, "completed_lessons": 0}
        subject_totals[subj]["total_lessons"] += 1

        entry = {
            "lesson_id": row["lesson_id"],
            "lesson_code": row["lesson_code"],
            "title": row["title"],
            "subject": subj,
            "class": row["grade"],
            "status": row["status"],
            "completion_percent": row["completion_percent"],
            "revision_count": row["revision_count"],
            "last_accessed_at": row["last_accessed_at"],
            "verified_quiz_attempt_id": row["verified_quiz_attempt_id"],
            "verified_quiz_score": row["verified_quiz_score"],
        }
        if row["status"] == "completed":
            completed_lessons.append(entry)
            subject_totals[subj]["completed_lessons"] += 1
        else:
            pending_lessons.append(entry)

        if row["revision_count"] > 0:
            revision_activity.append(
                {
                    "lesson_id": row["lesson_id"],
                    "title": row["title"],
                    "subject": subj,
                    "revision_count": row["revision_count"],
                    "last_accessed_at": row["last_accessed_at"],
                }
            )

    attempt_rows = conn.execute(
        """
        SELECT
            qa.id AS attempt_id,
            qa.quiz_id,
            qa.lesson_id,
            l.title AS lesson_title,
            l.subject,
            qa.score,
            qa.total_questions,
            ROUND((qa.score * 100.0) / qa.total_questions, 2) AS percentage,
            qa.attempted_at
        FROM quiz_attempts qa
        JOIN lessons l ON l.id = qa.lesson_id
        WHERE qa.student_id = ? AND qa.total_questions > 0
        ORDER BY qa.attempted_at DESC, qa.id DESC;
        """,
        (student_id,),
    ).fetchall()

    quiz_scores = [
        {
            "attempt_id": r["attempt_id"],
            "quiz_id": r["quiz_id"],
            "lesson_id": r["lesson_id"],
            "lesson_title": r["lesson_title"],
            "subject": r["subject"],
            "score": r["score"],
            "total_questions": r["total_questions"],
            "percentage": float(r["percentage"]),
            "attempted_at": r["attempted_at"],
        }
        for r in attempt_rows
    ]

    topic_rows = conn.execute(
        """
        SELECT
            l.subject,
            COUNT(*) AS attempts,
            ROUND(AVG((qa.score * 100.0) / qa.total_questions), 2) AS average_score
        FROM quiz_attempts qa
        JOIN lessons l ON l.id = qa.lesson_id
        WHERE qa.student_id = ? AND qa.total_questions > 0
        GROUP BY l.subject
        ORDER BY l.subject ASC;
        """,
        (student_id,),
    ).fetchall()

    quiz_by_subject = {r["subject"]: r for r in topic_rows}
    topic_performance = []
    for subj in sorted(subject_totals.keys()):
        q = quiz_by_subject.get(subj)
        topic_performance.append(
            {
                "subject": subj,
                "total_lessons": subject_totals[subj]["total_lessons"],
                "completed_lessons": subject_totals[subj]["completed_lessons"],
                "quiz_attempts": q["attempts"] if q else 0,
                "average_quiz_score": float(q["average_score"]) if q else 0.0,
            }
        )

    total_events = conn.execute(
        "SELECT COUNT(*) AS cnt FROM activity_events WHERE student_id = ?;",
        (student_id,),
    ).fetchone()["cnt"]

    offset = (activity_page - 1) * activity_limit
    activity_rows = conn.execute(
        """
        SELECT event_id, event_type, entity_type, entity_id, client_timestamp, sync_status
        FROM activity_events
        WHERE student_id = ?
        ORDER BY client_timestamp DESC, id DESC
        LIMIT ? OFFSET ?;
        """,
        (student_id, activity_limit, offset),
    ).fetchall()

    recent_activity = [
        {
            "event_id": r["event_id"],
            "event_type": r["event_type"],
            "entity_type": r["entity_type"],
            "entity_id": r["entity_id"],
            "timestamp": r["client_timestamp"],
            "sync_status": r["sync_status"],
        }
        for r in activity_rows
    ]

    total_pages = math.ceil(total_events / activity_limit) if total_events > 0 else 0

    return {
        "student_id": student_id,
        "completed_lessons": completed_lessons,
        "pending_lessons": pending_lessons,
        "quiz_attempts_count": len(quiz_scores),
        "quiz_scores": quiz_scores,
        "topic_performance": topic_performance,
        "recent_activity": recent_activity,
        "activity_pagination": {
            "current_page": activity_page,
            "page_size": activity_limit,
            "total_events": total_events,
            "total_pages": total_pages,
            "has_next": activity_page < total_pages,
            "has_previous": activity_page > 1 and total_pages > 0,
        },
        "revision_activity": revision_activity,
    }
