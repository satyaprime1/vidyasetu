"""Central Assessment Management service with lifecycle transitions and paper snapshots."""

import json
from database import db_session, db_transaction
from services.assessment_blueprint_service import select_questions_for_blueprint
from services.question_bank_service import (
    AssessmentDomainError,
    serialize_question,
    utc_now_iso,
)

VALID_ASSESSMENT_STATUSES = frozenset({"draft", "published", "active", "closed", "archived"})
ASSESSMENT_TRANSITIONS = {
    "draft": frozenset({"draft", "published", "active", "archived"}),
    "published": frozenset({"published", "active", "closed", "archived"}),
    "active": frozenset({"active", "closed", "archived"}),
    "closed": frozenset({"closed", "archived"}),
    "archived": frozenset({"archived"}),
}


def _serialize_assessment(row, questions=None):
    data = {
        "id": row["id"],
        "title": row["title"],
        "description": row["description"],
        "subject": row["subject"],
        "topic": row["topic"],
        "instructions": row["instructions"],
        "max_marks": row["max_marks"],
        "duration_minutes": row["duration_minutes"],
        "attempt_limit": row["attempt_limit"],
        "available_from": row["available_from"],
        "available_until": row["available_until"],
        "status": row["status"],
        "version": row["version"],
        "blueprint": json.loads(row["blueprint_json"]) if row["blueprint_json"] else None,
        "published_at": row["published_at"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }
    if questions is not None:
        data["questions"] = questions
    return data


def _serialize_snapshot_question(aq_row, include_answer_key=False):
    snap = json.loads(aq_row["question_snapshot_json"])
    if not include_answer_key:
        snap.pop("correct_answer", None)
        snap.pop("explanation", None)
    snap["section_name"] = aq_row["section_name"]
    snap["question_order"] = aq_row["question_order"]
    snap["marks"] = aq_row["marks"]
    return snap


def create_assessment(db_path, data, created_by=None):
    """Create a draft/published assessment from question_ids or a validated blueprint."""
    title = data.get("title")
    subject = data.get("subject")
    if not isinstance(title, str) or not title.strip():
        raise AssessmentDomainError("'title' must be a non-empty string", 400, "invalid_title")
    if not isinstance(subject, str) or not subject.strip():
        raise AssessmentDomainError("'subject' must be a non-empty string", 400, "invalid_subject")

    duration = data.get("duration_minutes", 30)
    attempt_limit = data.get("attempt_limit", 1)
    if isinstance(duration, bool) or not isinstance(duration, int) or duration < 1 or duration > 360:
        raise AssessmentDomainError("'duration_minutes' must be between 1 and 360", 400, "invalid_duration")
    if isinstance(attempt_limit, bool) or not isinstance(attempt_limit, int) or attempt_limit < 1 or attempt_limit > 20:
        raise AssessmentDomainError("'attempt_limit' must be between 1 and 20", 400, "invalid_attempt_limit")

    question_ids = data.get("question_ids")
    blueprint = data.get("blueprint")
    if not question_ids and not blueprint:
        raise AssessmentDomainError("Either 'question_ids' or 'blueprint' is required", 400, "missing_questions")

    now_iso = utc_now_iso()
    with db_transaction(db_path, immediate=True) as conn:
        if blueprint is not None:
            q_rows = select_questions_for_blueprint(conn, subject.strip(), blueprint)
        else:
            if not isinstance(question_ids, list) or not all(
                isinstance(qid, int) and not isinstance(qid, bool) and qid > 0 for qid in question_ids
            ):
                raise AssessmentDomainError("'question_ids' must be a non-empty list of integers", 400, "invalid_question_ids")
            placeholders = ",".join("?" for _ in question_ids)
            q_rows = conn.execute(
                f"SELECT * FROM question_bank WHERE id IN ({placeholders}) AND is_active = 1 ORDER BY id ASC;",
                question_ids,
            ).fetchall()
            if len(q_rows) != len(set(question_ids)):
                raise AssessmentDomainError("One or more requested questions were not found or inactive", 404, "question_not_found")

        max_marks = sum(int(r["marks"]) for r in q_rows)
        cur = conn.execute(
            """
            INSERT INTO assessments (
                title, description, subject, topic, instructions,
                max_marks, duration_minutes, attempt_limit,
                available_from, available_until, status, version,
                blueprint_json, created_by, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'draft', 1, ?, ?, ?, ?);
            """,
            (
                title.strip(),
                data.get("description").strip() if isinstance(data.get("description"), str) else None,
                subject.strip(),
                data.get("topic").strip() if isinstance(data.get("topic"), str) else None,
                data.get("instructions").strip() if isinstance(data.get("instructions"), str) else None,
                max_marks,
                duration,
                attempt_limit,
                data.get("available_from"),
                data.get("available_until"),
                json.dumps(blueprint) if blueprint is not None else None,
                created_by,
                now_iso,
                now_iso,
            ),
        )
        assessment_id = cur.lastrowid

        for idx, q_row in enumerate(q_rows, start=1):
            snap = serialize_question(q_row, include_answer_key=True)
            conn.execute(
                """
                INSERT INTO assessment_questions (
                    assessment_id, question_id, question_version, section_name,
                    question_order, marks, question_snapshot_json
                )
                VALUES (?, ?, ?, 'General', ?, ?, ?);
                """,
                (assessment_id, q_row["id"], q_row["version"], idx, q_row["marks"], json.dumps(snap)),
            )

        a_row = conn.execute("SELECT * FROM assessments WHERE id = ?;", (assessment_id,)).fetchone()
        aq_rows = conn.execute(
            "SELECT * FROM assessment_questions WHERE assessment_id = ? ORDER BY question_order ASC;",
            (assessment_id,),
        ).fetchall()
        return _serialize_assessment(
            a_row, [_serialize_snapshot_question(r, include_answer_key=True) for r in aq_rows]
        )


def list_assessments(db_path, *, is_admin=False, subject=None, status=None, page=1, limit=20):
    """List assessments; students only see published or active assessments."""
    clauses = []
    params = []
    if not is_admin:
        clauses.append("status IN ('published', 'active')")
    elif status:
        st = status.strip().lower()
        if st not in VALID_ASSESSMENT_STATUSES:
            raise AssessmentDomainError("Invalid assessment 'status'", 400, "invalid_status")
        clauses.append("status = ?")
        params.append(st)

    if subject:
        clauses.append("LOWER(subject) = LOWER(?)")
        params.append(subject.strip())

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    offset = (page - 1) * limit
    with db_session(db_path) as conn:
        total = conn.execute(f"SELECT COUNT(*) AS cnt FROM assessments {where_sql};", params).fetchone()["cnt"]
        rows = conn.execute(
            f"SELECT * FROM assessments {where_sql} ORDER BY id DESC LIMIT ? OFFSET ?;",
            [*params, limit, offset],
        ).fetchall()

    total_pages = (total + limit - 1) // limit if total > 0 else 0
    return {
        "pagination": {
            "current_page": page,
            "page_size": limit,
            "total_records": total,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_previous": page > 1 and total_pages > 0,
        },
        "assessments": [_serialize_assessment(r) for r in rows],
    }


def get_assessment_details(db_path, assessment_id, *, is_admin=False):
    """Retrieve assessment and snapshotted questions (hiding answer keys from students)."""
    with db_session(db_path) as conn:
        row = conn.execute("SELECT * FROM assessments WHERE id = ?;", (assessment_id,)).fetchone()
        if not row:
            raise AssessmentDomainError("Assessment not found", 404, "assessment_not_found")
        if not is_admin and row["status"] not in ("published", "active"):
            raise AssessmentDomainError("Assessment is not available", 403, "assessment_unavailable")
        aq_rows = conn.execute(
            "SELECT * FROM assessment_questions WHERE assessment_id = ? ORDER BY question_order ASC;",
            (assessment_id,),
        ).fetchall()
    return _serialize_assessment(
        row, [_serialize_snapshot_question(r, include_answer_key=is_admin) for r in aq_rows]
    )


def update_assessment(db_path, assessment_id, data):
    """Update assessment metadata or transition its lifecycle status."""
    now_iso = utc_now_iso()
    with db_transaction(db_path, immediate=True) as conn:
        row = conn.execute("SELECT * FROM assessments WHERE id = ?;", (assessment_id,)).fetchone()
        if not row:
            raise AssessmentDomainError("Assessment not found", 404, "assessment_not_found")

        new_status = row["status"]
        published_at = row["published_at"]
        if "status" in data and data["status"] is not None:
            target = str(data["status"]).strip().lower()
            if target not in VALID_ASSESSMENT_STATUSES:
                raise AssessmentDomainError("Invalid assessment 'status'", 400, "invalid_status")
            if target not in ASSESSMENT_TRANSITIONS[row["status"]]:
                raise AssessmentDomainError(
                    f"Cannot transition assessment from '{row['status']}' to '{target}'",
                    409,
                    "invalid_transition",
                )
            new_status = target
            if new_status in ("published", "active") and not published_at:
                published_at = now_iso

        new_title = data.get("title", row["title"])
        if not isinstance(new_title, str) or not new_title.strip():
            raise AssessmentDomainError("'title' must be a non-empty string", 400, "invalid_title")

        conn.execute(
            """
            UPDATE assessments
            SET title = ?,
                description = ?,
                instructions = ?,
                available_from = ?,
                available_until = ?,
                status = ?,
                published_at = ?,
                updated_at = ?
            WHERE id = ?;
            """,
            (
                new_title.strip(),
                data.get("description", row["description"]),
                data.get("instructions", row["instructions"]),
                data.get("available_from", row["available_from"]),
                data.get("available_until", row["available_until"]),
                new_status,
                published_at,
                now_iso,
                assessment_id,
            ),
        )
        updated = conn.execute("SELECT * FROM assessments WHERE id = ?;", (assessment_id,)).fetchone()
        return _serialize_assessment(updated)
