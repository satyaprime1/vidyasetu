"""Deterministic adaptive learning recommendations service."""

PRIORITY_RANK = {"high": 0, "medium": 1, "low": 2}


def generate_student_recommendations(conn, student_id, revision_threshold=60.0):
    """Build ranked revision recommendations from actual SQLite activity."""
    has_progress = (
        conn.execute(
            "SELECT 1 FROM learning_progress WHERE student_id = ? LIMIT 1;",
            (student_id,),
        ).fetchone()
        is not None
    )
    has_attempts = (
        conn.execute(
            "SELECT 1 FROM quiz_attempts WHERE student_id = ? LIMIT 1;",
            (student_id,),
        ).fetchone()
        is not None
    )
    has_events = (
        conn.execute(
            "SELECT 1 FROM activity_events WHERE student_id = ? LIMIT 1;",
            (student_id,),
        ).fetchone()
        is not None
    )
    has_history = has_progress or has_attempts or has_events

    if not has_history:
        starter_rows = conn.execute(
            "SELECT id, title, subject FROM lessons ORDER BY id ASC LIMIT 5;"
        ).fetchall()
        return {
            "student_id": student_id,
            "has_history": False,
            "recommendations": [
                {
                    "lesson_id": row["id"],
                    "topic_name": row["title"],
                    "subject": row["subject"],
                    "recommendation": f"Start with '{row['title']}' in {row['subject']}.",
                    "reason": "No prior learning activity recorded; suggested starting lesson.",
                    "priority": "low",
                    "score_percent": None,
                    "incorrect_count": 0,
                }
                for row in starter_rows
            ],
        }

    # 1. Repeated incorrect answers per lesson from quiz_responses
    incorrect_rows = conn.execute(
        """
        SELECT
            qa.lesson_id,
            COUNT(*) AS total_incorrect
        FROM quiz_responses qr
        JOIN quiz_attempts qa ON qa.id = qr.attempt_id
        WHERE qa.student_id = ? AND qr.is_correct = 0
        GROUP BY qa.lesson_id;
        """,
        (student_id,),
    ).fetchall()
    incorrect_by_lesson = {r["lesson_id"]: r["total_incorrect"] for r in incorrect_rows}

    # 2. Average quiz performance per lesson
    quiz_perf_rows = conn.execute(
        """
        SELECT
            l.id AS lesson_id,
            l.title,
            l.subject,
            COUNT(*) AS attempts,
            ROUND(AVG((qa.score * 100.0) / qa.total_questions), 2) AS avg_score
        FROM quiz_attempts qa
        JOIN lessons l ON l.id = qa.lesson_id
        WHERE qa.student_id = ? AND qa.total_questions > 0
        GROUP BY l.id, l.title, l.subject;
        """,
        (student_id,),
    ).fetchall()
    quiz_by_lesson = {r["lesson_id"]: r for r in quiz_perf_rows}

    # 3. Lesson progress status
    progress_rows = conn.execute(
        """
        SELECT
            l.id AS lesson_id,
            l.title,
            l.subject,
            COALESCE(lp.status, 'not_started') AS status,
            COALESCE(lp.completion_percent, 0) AS completion_percent
        FROM lessons l
        LEFT JOIN learning_progress lp
            ON lp.lesson_id = l.id AND lp.student_id = ?
        ORDER BY l.id ASC;
        """,
        (student_id,),
    ).fetchall()

    recommendations = []
    for row in progress_rows:
        lid = row["lesson_id"]
        status = row["status"]
        completion = row["completion_percent"]
        q_info = quiz_by_lesson.get(lid)
        avg_score = float(q_info["avg_score"]) if q_info else None
        inc_count = int(incorrect_by_lesson.get(lid, 0))

        # Skip completed lessons unless quiz performance is still below threshold or repeated errors exist
        if status == "completed" and (avg_score is None or avg_score >= revision_threshold) and inc_count < 2:
            continue

        if (avg_score is not None and avg_score < revision_threshold) or inc_count >= 2:
            priority = "high"
            reasons = []
            if inc_count >= 2:
                reasons.append(f"{inc_count} incorrect quiz answers recorded")
            if avg_score is not None and avg_score < revision_threshold:
                reasons.append(f"average quiz score {avg_score}% is below {revision_threshold}%")
            reason_text = "; ".join(reasons)
            rec_text = f"Revise '{row['title']}' and retake its practice quiz."
        elif status == "in_progress":
            priority = "medium"
            reason_text = f"Lesson is in progress ({completion}% complete)."
            rec_text = f"Finish remaining sections of '{row['title']}'."
        else:
            # not_started lesson
            priority = "low"
            reason_text = "Lesson has not been started yet."
            rec_text = f"Begin '{row['title']}' when ready."

        recommendations.append(
            {
                "lesson_id": lid,
                "topic_name": row["title"],
                "subject": row["subject"],
                "recommendation": rec_text,
                "reason": reason_text,
                "priority": priority,
                "score_percent": avg_score,
                "incorrect_count": inc_count,
            }
        )

    recommendations.sort(
        key=lambda r: (
            PRIORITY_RANK[r["priority"]],
            r["score_percent"] if r["score_percent"] is not None else 101.0,
            -r["incorrect_count"],
            r["lesson_id"],
        )
    )

    return {
        "student_id": student_id,
        "has_history": True,
        "recommendations": recommendations,
    }
