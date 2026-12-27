"""Unified Learner Evidence Service aggregating existing SQLite learning records."""

from datetime import datetime, timezone
import json
from database import db_session
from services.recommendation_service import generate_student_recommendations

SUPPORTED_EVIDENCE_TYPES = (
    {
        "evidence_type": "lesson_progress",
        "source_table": "learning_progress",
        "description": "Student lesson completion status and percentage progress.",
        "supports_lesson_filter": True,
        "supports_subject_filter": True,
    },
    {
        "evidence_type": "quiz_attempt",
        "source_table": "quiz_attempts",
        "description": "Server-graded quiz attempts with aggregated response accuracy metadata.",
        "supports_lesson_filter": True,
        "supports_subject_filter": True,
    },
    {
        "evidence_type": "activity_event",
        "source_table": "activity_events",
        "description": "Offline-first client activity and synchronization telemetry events.",
        "supports_lesson_filter": True,
        "supports_subject_filter": True,
    },
    {
        "evidence_type": "study_session",
        "source_table": "study_sessions",
        "description": "Scheduled and completed study planner sessions.",
        "supports_lesson_filter": True,
        "supports_subject_filter": True,
    },
    {
        "evidence_type": "goal_milestone",
        "source_table": "learning_goal_milestones",
        "description": "Learning goal milestone progress and completion records.",
        "supports_lesson_filter": False,
        "supports_subject_filter": False,
    },
    {
        "evidence_type": "student_note",
        "source_table": "notes",
        "description": "Student-authored lesson and study notes.",
        "supports_lesson_filter": True,
        "supports_subject_filter": True,
    },
    {
        "evidence_type": "recommendation_signal",
        "source_table": "recommendations_derived",
        "description": "Deterministic adaptive revision recommendations derived from learning history.",
        "supports_lesson_filter": True,
        "supports_subject_filter": True,
    },
)

VALID_EVIDENCE_TYPE_NAMES = frozenset(item["evidence_type"] for item in SUPPORTED_EVIDENCE_TYPES)
VALID_SOURCE_TABLES = frozenset(item["source_table"] for item in SUPPORTED_EVIDENCE_TYPES)


class LearnerEvidenceError(Exception):
    """Raised when learner evidence filters or inputs are invalid."""

    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def list_supported_evidence_types():
    """Return supported learner evidence types and source mappings."""
    return [dict(item) for item in SUPPORTED_EVIDENCE_TYPES]


def _normalize_date_bound(value, field_name, *, is_end=False):
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise LearnerEvidenceError(f"'{field_name}' must be a non-empty ISO date or timestamp", 400)
    raw = value.strip()
    if len(raw) == 10:
        try:
            datetime.strptime(raw, "%Y-%m-%d")
        except ValueError as exc:
            raise LearnerEvidenceError(f"'{field_name}' must be a valid YYYY-MM-DD or ISO-8601 timestamp", 400) from exc
        return f"{raw}T23:59:59Z" if is_end else f"{raw}T00:00:00Z"
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as exc:
        raise LearnerEvidenceError(f"'{field_name}' must be a valid YYYY-MM-DD or ISO-8601 timestamp", 400) from exc
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(timezone.utc)
    return parsed.strftime("%Y-%m-%dT%H:%M:%SZ")


def _normalize_timestamp_key(value):
    if not value or not isinstance(value, str):
        return ""
    raw = value.strip()
    if len(raw) == 10:
        return f"{raw}T00:00:00Z"
    if " " in raw and "T" not in raw:
        raw = raw.replace(" ", "T")
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if parsed.tzinfo is not None:
            parsed = parsed.astimezone(timezone.utc)
        return parsed.strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return raw


def validate_evidence_filters(
    *,
    evidence_type=None,
    source_table=None,
    lesson_id=None,
    subject=None,
    start_date=None,
    end_date=None,
    sort_order="desc",
):
    """Validate query filters for learner evidence retrieval."""
    resolved_type = None
    if evidence_type is not None:
        if not isinstance(evidence_type, str) or evidence_type.strip() not in VALID_EVIDENCE_TYPE_NAMES:
            raise LearnerEvidenceError(
                f"Invalid 'evidence_type'. Supported values: {', '.join(sorted(VALID_EVIDENCE_TYPE_NAMES))}",
                400,
            )
        resolved_type = evidence_type.strip()

    resolved_source = None
    if source_table is not None:
        if not isinstance(source_table, str) or source_table.strip() not in VALID_SOURCE_TABLES:
            raise LearnerEvidenceError(
                f"Invalid 'source_table'. Supported values: {', '.join(sorted(VALID_SOURCE_TABLES))}",
                400,
            )
        resolved_source = source_table.strip()

    resolved_lesson_id = None
    if lesson_id is not None:
        try:
            resolved_lesson_id = int(lesson_id)
        except (TypeError, ValueError) as exc:
            raise LearnerEvidenceError("'lesson_id' must be a positive integer", 400) from exc
        if resolved_lesson_id <= 0:
            raise LearnerEvidenceError("'lesson_id' must be a positive integer", 400)

    resolved_subject = None
    if subject is not None:
        if not isinstance(subject, str) or not subject.strip():
            raise LearnerEvidenceError("'subject' must be a non-empty string", 400)
        resolved_subject = subject.strip()

    resolved_start = _normalize_date_bound(start_date, "start_date", is_end=False)
    resolved_end = _normalize_date_bound(end_date, "end_date", is_end=True)
    if resolved_start and resolved_end and resolved_start > resolved_end:
        raise LearnerEvidenceError("'start_date' cannot be after 'end_date'", 400)

    resolved_sort = (sort_order or "desc").strip().lower() if isinstance(sort_order, str) else "desc"
    if resolved_sort not in ("asc", "desc"):
        raise LearnerEvidenceError("'sort_order' must be 'asc' or 'desc'", 400)

    return {
        "evidence_type": resolved_type,
        "source_table": resolved_source,
        "lesson_id": resolved_lesson_id,
        "subject": resolved_subject,
        "start_date": resolved_start,
        "end_date": resolved_end,
        "sort_order": resolved_sort,
    }


def _should_query_source(filters, evidence_type, source_table):
    if filters["evidence_type"] and filters["evidence_type"] != evidence_type:
        return False
    if filters["source_table"] and filters["source_table"] != source_table:
        return False
    return True


def _within_date_bounds(ts_value, start_date, end_date):
    norm = _normalize_timestamp_key(ts_value)
    if start_date and norm < start_date:
        return False
    if end_date and norm > end_date:
        return False
    return True


def _fetch_lesson_progress_evidence(conn, student_id, filters):
    if not _should_query_source(filters, "lesson_progress", "learning_progress"):
        return []
    clauses = ["lp.student_id = ?"]
    params = [student_id]
    if filters["lesson_id"] is not None:
        clauses.append("lp.lesson_id = ?")
        params.append(filters["lesson_id"])
    if filters["subject"] is not None:
        clauses.append("LOWER(l.subject) = LOWER(?)")
        params.append(filters["subject"])

    rows = conn.execute(
        f"""
        SELECT
            lp.id,
            lp.student_id,
            lp.lesson_id,
            lp.status,
            lp.completion_percent,
            lp.last_accessed_at,
            lp.sync_event_id,
            lp.created_at,
            lp.updated_at,
            l.title AS lesson_title,
            l.subject AS subject
        FROM learning_progress lp
        JOIN lessons l ON l.id = lp.lesson_id
        WHERE {' AND '.join(clauses)}
        """,
        params,
    ).fetchall()

    items = []
    for row in rows:
        occurred = row["last_accessed_at"] or row["updated_at"] or row["created_at"]
        if not _within_date_bounds(occurred, filters["start_date"], filters["end_date"]):
            continue
        items.append(
            {
                "evidence_id": f"learning_progress:{row['id']}",
                "student_id": row["student_id"],
                "evidence_type": "lesson_progress",
                "source_table": "learning_progress",
                "source_id": row["id"],
                "sync_event_id": row["sync_event_id"],
                "lesson_id": row["lesson_id"],
                "lesson_title": row["lesson_title"],
                "subject": row["subject"],
                "topic": row["lesson_title"],
                "occurred_at": occurred,
                "status": row["status"],
                "score_percent": float(row["completion_percent"]),
                "duration_minutes": None,
                "summary": f"Lesson '{row['lesson_title']}' progress: {row['status']} ({row['completion_percent']}%).",
                "metadata": {
                    "completion_percent": row["completion_percent"],
                    "last_accessed_at": row["last_accessed_at"],
                },
            }
        )
    return items


def _fetch_quiz_attempt_evidence(conn, student_id, filters):
    if not _should_query_source(filters, "quiz_attempt", "quiz_attempts"):
        return []
    clauses = ["qa.student_id = ?"]
    params = [student_id]
    if filters["lesson_id"] is not None:
        clauses.append("qa.lesson_id = ?")
        params.append(filters["lesson_id"])
    if filters["subject"] is not None:
        clauses.append("LOWER(l.subject) = LOWER(?)")
        params.append(filters["subject"])

    rows = conn.execute(
        f"""
        SELECT
            qa.id,
            qa.student_id,
            qa.lesson_id,
            qa.score,
            qa.total_questions,
            qa.attempted_at,
            qa.sync_event_id,
            l.title AS lesson_title,
            l.subject AS subject,
            COUNT(qr.id) AS response_count,
            COALESCE(SUM(CASE WHEN qr.is_correct = 1 THEN 1 ELSE 0 END), 0) AS correct_responses
        FROM quiz_attempts qa
        JOIN lessons l ON l.id = qa.lesson_id
        LEFT JOIN quiz_responses qr ON qr.attempt_id = qa.id
        WHERE {' AND '.join(clauses)}
        GROUP BY qa.id
        """,
        params,
    ).fetchall()

    items = []
    for row in rows:
        occurred = row["attempted_at"]
        if not _within_date_bounds(occurred, filters["start_date"], filters["end_date"]):
            continue
        total_q = row["total_questions"] or 1
        pct = round((float(row["score"]) / float(total_q)) * 100.0, 2)
        items.append(
            {
                "evidence_id": f"quiz_attempts:{row['id']}",
                "student_id": row["student_id"],
                "evidence_type": "quiz_attempt",
                "source_table": "quiz_attempts",
                "source_id": row["id"],
                "sync_event_id": row["sync_event_id"],
                "lesson_id": row["lesson_id"],
                "lesson_title": row["lesson_title"],
                "subject": row["subject"],
                "topic": row["lesson_title"],
                "occurred_at": occurred,
                "status": "passed" if pct >= 60.0 else "needs_review",
                "score_percent": pct,
                "duration_minutes": None,
                "summary": f"Quiz attempt on '{row['lesson_title']}': {row['score']}/{row['total_questions']} ({pct}%).",
                "metadata": {
                    "score": row["score"],
                    "total_questions": row["total_questions"],
                    "response_count": row["response_count"],
                    "correct_responses": row["correct_responses"],
                    "incorrect_responses": max(0, row["response_count"] - row["correct_responses"]),
                },
            }
        )
    return items


def _fetch_activity_event_evidence(conn, student_id, filters):
    if not _should_query_source(filters, "activity_event", "activity_events"):
        return []
    clauses = ["ae.student_id = ?"]
    params = [student_id]
    if filters["lesson_id"] is not None:
        clauses.append("(ae.entity_type = 'lesson' AND ae.entity_id = ?)")
        params.append(str(filters["lesson_id"]))
    if filters["subject"] is not None:
        clauses.append("LOWER(l.subject) = LOWER(?)")
        params.append(filters["subject"])

    rows = conn.execute(
        f"""
        SELECT
            ae.id,
            ae.event_id,
            ae.student_id,
            ae.event_type,
            ae.entity_type,
            ae.entity_id,
            ae.client_timestamp,
            ae.sync_status,
            ae.lifecycle_state,
            l.id AS resolved_lesson_id,
            l.title AS lesson_title,
            l.subject AS subject
        FROM activity_events ae
        LEFT JOIN lessons l
            ON ae.entity_type = 'lesson' AND CAST(ae.entity_id AS INTEGER) = l.id
        WHERE {' AND '.join(clauses)}
        """,
        params,
    ).fetchall()

    items = []
    for row in rows:
        occurred = row["client_timestamp"]
        if not _within_date_bounds(occurred, filters["start_date"], filters["end_date"]):
            continue
        items.append(
            {
                "evidence_id": f"activity_events:{row['id']}",
                "student_id": row["student_id"],
                "evidence_type": "activity_event",
                "source_table": "activity_events",
                "source_id": row["id"],
                "sync_event_id": row["event_id"],
                "lesson_id": row["resolved_lesson_id"],
                "lesson_title": row["lesson_title"],
                "subject": row["subject"],
                "topic": row["lesson_title"] or f"{row['entity_type']}:{row['entity_id']}",
                "occurred_at": occurred,
                "status": row["sync_status"],
                "score_percent": None,
                "duration_minutes": None,
                "summary": f"Activity '{row['event_type']}' on {row['entity_type']} ({row['entity_id']}).",
                "metadata": {
                    "event_type": row["event_type"],
                    "entity_type": row["entity_type"],
                    "entity_id": row["entity_id"],
                    "sync_status": row["sync_status"],
                    "lifecycle_state": row["lifecycle_state"],
                },
            }
        )
    return items


def _fetch_study_session_evidence(conn, student_id, filters):
    if not _should_query_source(filters, "study_session", "study_sessions"):
        return []
    clauses = ["ss.student_id = ?"]
    params = [student_id]
    if filters["lesson_id"] is not None:
        clauses.append("ss.lesson_id = ?")
        params.append(filters["lesson_id"])
    if filters["subject"] is not None:
        clauses.append("(LOWER(COALESCE(l.subject, '')) = LOWER(?) OR LOWER(ss.subject_or_topic) = LOWER(?))")
        params.extend([filters["subject"], filters["subject"]])

    rows = conn.execute(
        f"""
        SELECT
            ss.id,
            ss.student_id,
            ss.plan_id,
            ss.lesson_id,
            ss.subject_or_topic,
            ss.scheduled_date,
            ss.start_time,
            ss.planned_duration_minutes,
            ss.status,
            ss.actual_study_minutes,
            ss.completed_at,
            ss.updated_at,
            l.title AS lesson_title,
            l.subject AS lesson_subject
        FROM study_sessions ss
        LEFT JOIN lessons l ON l.id = ss.lesson_id
        WHERE {' AND '.join(clauses)}
        """,
        params,
    ).fetchall()

    items = []
    for row in rows:
        occurred = row["completed_at"] or f"{row['scheduled_date']}T{row['start_time']}:00Z"
        if not _within_date_bounds(occurred, filters["start_date"], filters["end_date"]):
            continue
        duration = row["actual_study_minutes"] if row["actual_study_minutes"] is not None else row["planned_duration_minutes"]
        items.append(
            {
                "evidence_id": f"study_sessions:{row['id']}",
                "student_id": row["student_id"],
                "evidence_type": "study_session",
                "source_table": "study_sessions",
                "source_id": row["id"],
                "sync_event_id": None,
                "lesson_id": row["lesson_id"],
                "lesson_title": row["lesson_title"],
                "subject": row["lesson_subject"] or row["subject_or_topic"],
                "topic": row["lesson_title"] or row["subject_or_topic"],
                "occurred_at": occurred,
                "status": row["status"],
                "score_percent": None,
                "duration_minutes": duration,
                "summary": f"Study session '{row['subject_or_topic']}' ({row['status']}, {duration} min).",
                "metadata": {
                    "plan_id": row["plan_id"],
                    "scheduled_date": row["scheduled_date"],
                    "planned_duration_minutes": row["planned_duration_minutes"],
                    "actual_study_minutes": row["actual_study_minutes"],
                },
            }
        )
    return items


def _fetch_goal_milestone_evidence(conn, student_id, filters):
    if not _should_query_source(filters, "goal_milestone", "learning_goal_milestones"):
        return []
    if filters["lesson_id"] is not None or filters["subject"] is not None:
        return []

    rows = conn.execute(
        """
        SELECT
            lgm.id,
            lgm.goal_id,
            lgm.student_id,
            lgm.title,
            lgm.target_value,
            lgm.current_value,
            lgm.is_completed,
            lgm.completed_at,
            lgm.updated_at,
            lgm.created_at,
            COALESCE(sp.title, 'Study Goal') AS goal_title
        FROM learning_goal_milestones lgm
        JOIN study_goals sg ON sg.id = lgm.goal_id
        LEFT JOIN study_plans sp ON sp.id = sg.plan_id
        WHERE lgm.student_id = ?
        """,
        (student_id,),
    ).fetchall()

    items = []
    for row in rows:
        occurred = row["completed_at"] or row["updated_at"] or row["created_at"]
        if not _within_date_bounds(occurred, filters["start_date"], filters["end_date"]):
            continue
        target = row["target_value"] or 1
        pct = round(min(100.0, (float(row["current_value"]) / float(target)) * 100.0), 2)
        items.append(
            {
                "evidence_id": f"learning_goal_milestones:{row['id']}",
                "student_id": row["student_id"],
                "evidence_type": "goal_milestone",
                "source_table": "learning_goal_milestones",
                "source_id": row["id"],
                "sync_event_id": None,
                "lesson_id": None,
                "lesson_title": None,
                "subject": None,
                "topic": row["goal_title"],
                "occurred_at": occurred,
                "status": "completed" if row["is_completed"] else "in_progress",
                "score_percent": pct,
                "duration_minutes": None,
                "summary": f"Milestone '{row['title']}' for goal '{row['goal_title']}': {row['current_value']}/{row['target_value']}.",
                "metadata": {
                    "goal_id": row["goal_id"],
                    "goal_title": row["goal_title"],
                    "is_completed": bool(row["is_completed"]),
                },
            }
        )
    return items


def _fetch_note_evidence(conn, student_id, filters):
    if not _should_query_source(filters, "student_note", "notes"):
        return []
    clauses = ["n.student_id = ?"]
    params = [student_id]
    if filters["lesson_id"] is not None:
        clauses.append("n.lesson_id = ?")
        params.append(filters["lesson_id"])
    if filters["subject"] is not None:
        clauses.append("LOWER(COALESCE(l.subject, '')) = LOWER(?)")
        params.append(filters["subject"])

    rows = conn.execute(
        f"""
        SELECT
            n.id,
            n.student_id,
            n.lesson_id,
            n.title,
            n.language,
            n.sync_event_id,
            n.created_at,
            n.updated_at,
            l.title AS lesson_title,
            l.subject AS subject
        FROM notes n
        LEFT JOIN lessons l ON l.id = n.lesson_id
        WHERE {' AND '.join(clauses)}
        """,
        params,
    ).fetchall()

    items = []
    for row in rows:
        occurred = row["updated_at"] or row["created_at"]
        if not _within_date_bounds(occurred, filters["start_date"], filters["end_date"]):
            continue
        items.append(
            {
                "evidence_id": f"notes:{row['id']}",
                "student_id": row["student_id"],
                "evidence_type": "student_note",
                "source_table": "notes",
                "source_id": row["id"],
                "sync_event_id": row["sync_event_id"],
                "lesson_id": row["lesson_id"],
                "lesson_title": row["lesson_title"],
                "subject": row["subject"],
                "topic": row["lesson_title"] or row["title"],
                "occurred_at": occurred,
                "status": "saved",
                "score_percent": None,
                "duration_minutes": None,
                "summary": f"Note '{row['title']}' ({row['language']}).",
                "metadata": {
                    "note_title": row["title"],
                    "language": row["language"],
                },
            }
        )
    return items


def _fetch_recommendation_evidence(conn, student_id, filters, include_recommendations):
    wants_recs = include_recommendations or filters["evidence_type"] == "recommendation_signal" or filters["source_table"] == "recommendations_derived"
    if not wants_recs:
        return []
    if not _should_query_source(filters, "recommendation_signal", "recommendations_derived"):
        return []

    rec_payload = generate_student_recommendations(conn, student_id)
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    items = []
    for idx, rec in enumerate(rec_payload.get("recommendations", []), start=1):
        rec_lesson_id = rec.get("lesson_id")
        rec_subject = rec.get("subject")
        if filters["lesson_id"] is not None and rec_lesson_id != filters["lesson_id"]:
            continue
        if filters["subject"] is not None and (not rec_subject or rec_subject.lower() != filters["subject"].lower()):
            continue
        if not _within_date_bounds(now_iso, filters["start_date"], filters["end_date"]):
            continue
        items.append(
            {
                "evidence_id": f"recommendations_derived:{student_id}:{rec_lesson_id or idx}",
                "student_id": student_id,
                "evidence_type": "recommendation_signal",
                "source_table": "recommendations_derived",
                "source_id": rec_lesson_id or idx,
                "sync_event_id": None,
                "lesson_id": rec_lesson_id,
                "lesson_title": rec.get("topic_name"),
                "subject": rec_subject,
                "topic": rec.get("topic_name"),
                "occurred_at": now_iso,
                "status": rec.get("priority", "low"),
                "score_percent": rec.get("score_percent"),
                "duration_minutes": None,
                "summary": rec.get("recommendation"),
                "metadata": {
                    "priority": rec.get("priority"),
                    "reason": rec.get("reason"),
                    "incorrect_count": rec.get("incorrect_count", 0),
                },
            }
        )
    return items


def _collect_evidence_items(conn, student_id, filters, *, include_recommendations=False):
    items = []
    items.extend(_fetch_lesson_progress_evidence(conn, student_id, filters))
    items.extend(_fetch_quiz_attempt_evidence(conn, student_id, filters))
    items.extend(_fetch_activity_event_evidence(conn, student_id, filters))
    items.extend(_fetch_study_session_evidence(conn, student_id, filters))
    items.extend(_fetch_goal_milestone_evidence(conn, student_id, filters))
    items.extend(_fetch_note_evidence(conn, student_id, filters))
    items.extend(_fetch_recommendation_evidence(conn, student_id, filters, include_recommendations))

    reverse = filters["sort_order"] == "desc"
    items.sort(
        key=lambda item: (_normalize_timestamp_key(item["occurred_at"]), item["evidence_id"]),
        reverse=reverse,
    )
    return items


def query_learner_evidence(
    db_path,
    student_id,
    *,
    page=1,
    limit=20,
    evidence_type=None,
    source_table=None,
    lesson_id=None,
    subject=None,
    start_date=None,
    end_date=None,
    sort_order="desc",
    include_recommendations=False,
):
    """Query unified, paginated learner evidence with deterministic filtering."""
    filters = validate_evidence_filters(
        evidence_type=evidence_type,
        source_table=source_table,
        lesson_id=lesson_id,
        subject=subject,
        start_date=start_date,
        end_date=end_date,
        sort_order=sort_order,
    )
    with db_session(db_path) as conn:
        all_items = _collect_evidence_items(
            conn,
            student_id,
            filters,
            include_recommendations=include_recommendations,
        )

    total_records = len(all_items)
    total_pages = (total_records + limit - 1) // limit if total_records > 0 else 0
    offset = (page - 1) * limit
    paged_items = all_items[offset : offset + limit]

    return {
        "student_id": student_id,
        "filters": filters,
        "pagination": {
            "current_page": page,
            "page_size": limit,
            "total_records": total_records,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_previous": page > 1 and total_pages > 0,
        },
        "evidence": paged_items,
    }


def get_learner_evidence_history(
    db_path,
    student_id,
    *,
    page=1,
    limit=20,
    evidence_type=None,
    lesson_id=None,
    subject=None,
    start_date=None,
    end_date=None,
    sort_order="desc",
):
    """Return chronological learner evidence timeline."""
    result = query_learner_evidence(
        db_path,
        student_id,
        page=page,
        limit=limit,
        evidence_type=evidence_type,
        lesson_id=lesson_id,
        subject=subject,
        start_date=start_date,
        end_date=end_date,
        sort_order=sort_order,
        include_recommendations=False,
    )
    evidence = result["evidence"]
    result["timeline_span"] = {
        "first_item_at": evidence[-1]["occurred_at"] if evidence and sort_order == "desc" else (evidence[0]["occurred_at"] if evidence else None),
        "latest_item_at": evidence[0]["occurred_at"] if evidence and sort_order == "desc" else (evidence[-1]["occurred_at"] if evidence else None),
    }
    return result


def get_learner_evidence_summary(
    db_path,
    student_id,
    *,
    start_date=None,
    end_date=None,
    include_recommendations=True,
):
    """Compute a unified summary across all learner evidence sources."""
    filters = validate_evidence_filters(start_date=start_date, end_date=end_date, sort_order="desc")
    with db_session(db_path) as conn:
        items = _collect_evidence_items(
            conn,
            student_id,
            filters,
            include_recommendations=include_recommendations,
        )

    counts_by_type = {}
    counts_by_source = {}
    completed_lessons = 0
    in_progress_lessons = 0
    quiz_scores = []
    study_minutes = 0
    rec_count = 0
    timestamps = []

    for item in items:
        et = item["evidence_type"]
        st = item["source_table"]
        counts_by_type[et] = counts_by_type.get(et, 0) + 1
        counts_by_source[st] = counts_by_source.get(st, 0) + 1
        if item["occurred_at"]:
            timestamps.append((_normalize_timestamp_key(item["occurred_at"]), item["occurred_at"]))
        if et == "lesson_progress":
            if item["status"] == "completed":
                completed_lessons += 1
            elif item["status"] == "in_progress":
                in_progress_lessons += 1
        elif et == "quiz_attempt" and item["score_percent"] is not None:
            quiz_scores.append(item["score_percent"])
        elif et == "study_session" and item["duration_minutes"] is not None:
            study_minutes += int(item["duration_minutes"])
        elif et == "recommendation_signal":
            rec_count += 1

    timestamps.sort(key=lambda pair: pair[0])
    avg_quiz = round(sum(quiz_scores) / len(quiz_scores), 2) if quiz_scores else None

    return {
        "student_id": student_id,
        "has_evidence": len(items) > 0,
        "total_evidence_count": len(items),
        "counts_by_type": counts_by_type,
        "counts_by_source": counts_by_source,
        "completion_summary": {
            "completed_lessons": completed_lessons,
            "in_progress_lessons": in_progress_lessons,
        },
        "quiz_summary": {
            "attempts_count": len(quiz_scores),
            "average_score_percent": avg_quiz,
        },
        "study_time_minutes": study_minutes,
        "active_recommendations_count": rec_count,
        "first_evidence_at": timestamps[0][1] if timestamps else None,
        "latest_evidence_at": timestamps[-1][1] if timestamps else None,
    }


def get_learner_evidence_by_topic(
    db_path,
    student_id,
    *,
    subject=None,
    start_date=None,
    end_date=None,
):
    """Aggregate learner evidence grouped by subject and topic."""
    filters = validate_evidence_filters(subject=subject, start_date=start_date, end_date=end_date, sort_order="desc")
    with db_session(db_path) as conn:
        items = _collect_evidence_items(
            conn,
            student_id,
            filters,
            include_recommendations=True,
        )

    buckets = {}
    for item in items:
        subj = item["subject"] or "General"
        topic = item["topic"] or "General"
        key = (subj, topic)
        bucket = buckets.setdefault(
            key,
            {
                "subject": subj,
                "topic": topic,
                "evidence_count": 0,
                "evidence_types": set(),
                "quiz_scores": [],
                "latest_progress_percent": None,
                "study_time_minutes": 0,
                "latest_evidence_at": item["occurred_at"],
            },
        )
        bucket["evidence_count"] += 1
        bucket["evidence_types"].add(item["evidence_type"])
        if item["evidence_type"] == "quiz_attempt" and item["score_percent"] is not None:
            bucket["quiz_scores"].append(item["score_percent"])
        if item["evidence_type"] == "lesson_progress" and bucket["latest_progress_percent"] is None:
            bucket["latest_progress_percent"] = item["score_percent"]
        if item["evidence_type"] == "study_session" and item["duration_minutes"] is not None:
            bucket["study_time_minutes"] += int(item["duration_minutes"])

    topics = []
    for bucket in buckets.values():
        scores = bucket["quiz_scores"]
        topics.append(
            {
                "subject": bucket["subject"],
                "topic": bucket["topic"],
                "evidence_count": bucket["evidence_count"],
                "evidence_types": sorted(bucket["evidence_types"]),
                "quiz_attempts": len(scores),
                "average_quiz_score_percent": round(sum(scores) / len(scores), 2) if scores else None,
                "latest_progress_percent": bucket["latest_progress_percent"],
                "study_time_minutes": bucket["study_time_minutes"],
                "latest_evidence_at": bucket["latest_evidence_at"],
            }
        )

    topics.sort(key=lambda row: (-row["evidence_count"], row["subject"], row["topic"]))
    return {
        "student_id": student_id,
        "topic_count": len(topics),
        "topics": topics,
    }
