"""Unified Learning Journey Management Service (Round 10)."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any

from database import db_session, db_transaction

ACTIVITY_TYPES = frozenset(
    {
        "lesson_reading",
        "simplified_explanation",
        "telugu_explanation",
        "audio_explanation",
        "visual_diagram",
        "interactive_activity",
        "practice_quiz",
        "revision_session",
        "formal_assessment",
        "ai_tutor_session",
        "offline_package_study",
    }
)

JOURNEY_STATUSES = frozenset({"CREATED", "ACTIVE", "PAUSED", "COMPLETED", "CANCELLED"})
GOAL_STATUSES = frozenset({"active", "paused", "completed", "cancelled"})
ACTIVITY_STATUSES = frozenset({"pending", "active", "completed", "skipped", "cancelled"})


class JourneyServiceError(Exception):
    """Domain error raised by Round 10 journey services."""

    def __init__(
        self,
        message: str,
        status_code: int = 400,
        error_code: str = "JOURNEY_ERROR",
        details: Any = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        self.details = details


class ValidationError(JourneyServiceError):
    def __init__(self, message: str, details: Any = None) -> None:
        super().__init__(message, status_code=400, error_code="VALIDATION_ERROR", details=details)


class NotFoundError(JourneyServiceError):
    def __init__(self, message: str, details: Any = None) -> None:
        super().__init__(message, status_code=404, error_code="NOT_FOUND", details=details)


class ConflictError(JourneyServiceError):
    def __init__(self, message: str, details: Any = None) -> None:
        super().__init__(message, status_code=409, error_code="CONFLICT", details=details)


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _dump_json(value: Any, default: str = "{}") -> str:
    if value is None:
        return default
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _load_json(raw: str | None, fallback: Any) -> Any:
    if not raw:
        return fallback
    try:
        return json.loads(raw)
    except (TypeError, ValueError):
        return fallback


def _ensure_student_exists(conn, student_id: str) -> None:
    if not isinstance(student_id, str) or not student_id.strip():
        raise ValidationError("Field 'student_id' must be a non-empty string.")


def _serialize_goal(row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "goal_code": row["goal_code"],
        "student_id": row["student_id"],
        "title": row["title"],
        "subject": row["subject"],
        "priority": row["priority"],
        "status": row["status"],
        "target_date": row["target_date"],
        "target_info": _load_json(row["target_info_json"], {}),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def _serialize_activity(row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "journey_id": row["journey_id"],
        "student_id": row["student_id"],
        "activity_type": row["activity_type"],
        "title": row["title"],
        "lesson_id": row["lesson_id"],
        "assessment_id": row["assessment_id"],
        "sequence_number": row["sequence_number"],
        "status": row["status"],
        "activity_event_id": row["activity_event_id"],
        "payload": _load_json(row["payload_json"], {}),
        "outcome": _load_json(row["outcome_json"], {}),
        "started_at": row["started_at"],
        "completed_at": row["completed_at"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def _serialize_journey(row, activities: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {
        "id": row["id"],
        "journey_code": row["journey_code"],
        "student_id": row["student_id"],
        "goal_id": row["goal_id"],
        "title": row["title"],
        "description": row["description"],
        "status": row["status"],
        "version": row["version"],
        "idempotency_key": row["idempotency_key"],
        "metadata": _load_json(row["metadata_json"], {}),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "completed_at": row["completed_at"],
    }
    if activities is not None:
        result["activities"] = activities
    return result


def _serialize_history(row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "journey_id": row["journey_id"],
        "student_id": row["student_id"],
        "version": row["version"],
        "event_type": row["event_type"],
        "previous_status": row["previous_status"],
        "new_status": row["new_status"],
        "actor_type": row["actor_type"],
        "details": _load_json(row["details_json"], {}),
        "created_at": row["created_at"],
    }


def _record_journey_history(
    conn,
    *,
    journey_id: int,
    student_id: str,
    version: int,
    event_type: str,
    previous_status: str | None,
    new_status: str | None,
    actor_type: str = "system",
    details: dict[str, Any] | None = None,
) -> None:
    conn.execute(
        """
        INSERT INTO learning_journey_history (
            journey_id, student_id, version, event_type,
            previous_status, new_status, actor_type, details_json, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            journey_id,
            student_id,
            version,
            event_type,
            previous_status,
            new_status,
            actor_type,
            _dump_json(details or {}),
            _utc_now(),
        ),
    )


def create_learning_goal(student_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    title = payload.get("title")
    if not isinstance(title, str) or not title.strip():
        raise ValidationError("Field 'title' must be a non-empty string.")

    priority = payload.get("priority", 1)
    if not isinstance(priority, int) or isinstance(priority, bool) or priority < 1:
        raise ValidationError("Field 'priority' must be a positive integer.")

    status = payload.get("status", "active")
    if status not in GOAL_STATUSES:
        raise ValidationError(f"Field 'status' must be one of {sorted(GOAL_STATUSES)}.")

    goal_code = payload.get("goal_code") or f"goal-{uuid.uuid4().hex[:12]}"
    subject = payload.get("subject")
    target_date = payload.get("target_date")
    target_info = payload.get("target_info") if payload.get("target_info") is not None else {}
    if not isinstance(target_info, dict):
        raise ValidationError("Field 'target_info' must be a JSON object.")

    now = _utc_now()
    with db_transaction() as conn:
        _ensure_student_exists(conn, student_id)
        existing = conn.execute(
            "SELECT id FROM learning_goals WHERE goal_code = ?",
            (goal_code,),
        ).fetchone()
        if existing is not None:
            raise ConflictError(f"Goal with goal_code '{goal_code}' already exists.")

        cursor = conn.execute(
            """
            INSERT INTO learning_goals (
                goal_code, student_id, title, subject, priority,
                status, target_date, target_info_json, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                goal_code,
                student_id,
                title.strip(),
                subject.strip() if isinstance(subject, str) and subject.strip() else None,
                priority,
                status,
                target_date,
                _dump_json(target_info),
                now,
                now,
            ),
        )
        row = conn.execute(
            "SELECT * FROM learning_goals WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()
        return _serialize_goal(row)


def list_student_learning_goals(student_id: str, status: str | None = None) -> list[dict[str, Any]]:
    if status is not None and status not in GOAL_STATUSES:
        raise ValidationError(f"Field 'status' must be one of {sorted(GOAL_STATUSES)}.")

    with db_session() as conn:
        _ensure_student_exists(conn, student_id)
        if status is not None:
            rows = conn.execute(
                """
                SELECT * FROM learning_goals
                WHERE student_id = ? AND status = ?
                ORDER BY priority ASC, id DESC
                """,
                (student_id, status),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT * FROM learning_goals
                WHERE student_id = ?
                ORDER BY priority ASC, id DESC
                """,
                (student_id,),
            ).fetchall()
        return [_serialize_goal(r) for r in rows]


def update_learning_goal(
    goal_id: int,
    payload: dict[str, Any],
    student_id: str | None = None,
) -> dict[str, Any]:
    with db_transaction() as conn:
        row = conn.execute("SELECT * FROM learning_goals WHERE id = ?", (goal_id,)).fetchone()
        if row is None or (student_id is not None and row["student_id"] != student_id):
            raise NotFoundError(f"Learning goal {goal_id} not found.")

        title = payload.get("title", row["title"])
        if not isinstance(title, str) or not title.strip():
            raise ValidationError("Field 'title' must be a non-empty string.")

        priority = payload.get("priority", row["priority"])
        if not isinstance(priority, int) or isinstance(priority, bool) or priority < 1:
            raise ValidationError("Field 'priority' must be a positive integer.")

        status = payload.get("status", row["status"])
        if status not in GOAL_STATUSES:
            raise ValidationError(f"Field 'status' must be one of {sorted(GOAL_STATUSES)}.")

        subject = payload.get("subject", row["subject"])
        target_date = payload.get("target_date", row["target_date"])
        target_info = (
            payload["target_info"]
            if "target_info" in payload
            else _load_json(row["target_info_json"], {})
        )
        if not isinstance(target_info, dict):
            raise ValidationError("Field 'target_info' must be a JSON object.")

        conn.execute(
            """
            UPDATE learning_goals
            SET title = ?, subject = ?, priority = ?, status = ?,
                target_date = ?, target_info_json = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                title.strip(),
                subject.strip() if isinstance(subject, str) and subject.strip() else None,
                priority,
                status,
                target_date,
                _dump_json(target_info),
                _utc_now(),
                goal_id,
            ),
        )
        updated = conn.execute("SELECT * FROM learning_goals WHERE id = ?", (goal_id,)).fetchone()
        return _serialize_goal(updated)


def _insert_activity_row(
    conn,
    *,
    journey_id: int,
    student_id: str,
    item: dict[str, Any],
    default_seq: int | None = None,
) -> dict[str, Any]:
    activity_type = item.get("activity_type")
    if activity_type not in ACTIVITY_TYPES:
        raise ValidationError(
            f"Invalid activity_type '{activity_type}'. Must be one of {sorted(ACTIVITY_TYPES)}."
        )

    title = item.get("title")
    if not isinstance(title, str) or not title.strip():
        raise ValidationError("Activity 'title' must be a non-empty string.")

    seq = item.get("sequence_number", default_seq)
    if seq is None:
        max_row = conn.execute(
            "SELECT COALESCE(MAX(sequence_number), 0) AS max_seq FROM learning_journey_activities WHERE journey_id = ?",
            (journey_id,),
        ).fetchone()
        seq = int(max_row["max_seq"]) + 1
    elif not isinstance(seq, int) or isinstance(seq, bool) or seq < 1:
        raise ValidationError("Activity 'sequence_number' must be a positive integer.")

    lesson_id = item.get("lesson_id")
    if lesson_id is not None:
        if conn.execute("SELECT id FROM lessons WHERE id = ?", (lesson_id,)).fetchone() is None:
            raise NotFoundError(f"Referenced lesson {lesson_id} not found.")

    assessment_id = item.get("assessment_id")
    if assessment_id is not None:
        if conn.execute("SELECT id FROM assessments WHERE id = ?", (assessment_id,)).fetchone() is None:
            raise NotFoundError(f"Referenced assessment {assessment_id} not found.")

    activity_event_id = item.get("activity_event_id")
    if activity_event_id is not None:
        if not isinstance(activity_event_id, str) or not activity_event_id.strip():
            raise ValidationError("Field 'activity_event_id' must be a non-empty string when provided.")
        existing_evt = conn.execute(
            "SELECT * FROM learning_journey_activities WHERE activity_event_id = ?",
            (activity_event_id.strip(),),
        ).fetchone()
        if existing_evt is not None:
            if existing_evt["journey_id"] != journey_id:
                raise ConflictError("activity_event_id is already bound to another journey.")
            return _serialize_activity(existing_evt)

    dup_seq = conn.execute(
        "SELECT id FROM learning_journey_activities WHERE journey_id = ? AND sequence_number = ?",
        (journey_id, seq),
    ).fetchone()
    if dup_seq is not None:
        raise ConflictError(f"Sequence number {seq} already exists in journey {journey_id}.")

    payload_obj = item.get("payload") if item.get("payload") is not None else {}
    if not isinstance(payload_obj, dict):
        raise ValidationError("Activity 'payload' must be a JSON object.")

    now = _utc_now()
    cursor = conn.execute(
        """
        INSERT INTO learning_journey_activities (
            journey_id, student_id, activity_type, title, lesson_id,
            assessment_id, sequence_number, status, activity_event_id,
            payload_json, outcome_json, created_at, updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?, '{}', ?, ?)
        """,
        (
            journey_id,
            student_id,
            activity_type,
            title.strip(),
            lesson_id,
            assessment_id,
            seq,
            activity_event_id.strip() if isinstance(activity_event_id, str) else None,
            _dump_json(payload_obj),
            now,
            now,
        ),
    )
    row = conn.execute(
        "SELECT * FROM learning_journey_activities WHERE id = ?",
        (cursor.lastrowid,),
    ).fetchone()
    return _serialize_activity(row)


def create_learning_journey(
    student_id: str,
    payload: dict[str, Any],
    actor_type: str = "system",
) -> tuple[dict[str, Any], bool]:
    title = payload.get("title")
    if not isinstance(title, str) or not title.strip():
        raise ValidationError("Field 'title' must be a non-empty string.")

    status = payload.get("status", "CREATED")
    if status not in {"CREATED", "ACTIVE"}:
        raise ValidationError("Initial journey status must be 'CREATED' or 'ACTIVE'.")

    idempotency_key = payload.get("idempotency_key")
    if idempotency_key is not None and (not isinstance(idempotency_key, str) or not idempotency_key.strip()):
        raise ValidationError("Field 'idempotency_key' must be a non-empty string when provided.")

    metadata = payload.get("metadata") if payload.get("metadata") is not None else {}
    if not isinstance(metadata, dict):
        raise ValidationError("Field 'metadata' must be a JSON object.")

    activities_input = payload.get("activities", [])
    if not isinstance(activities_input, list):
        raise ValidationError("Field 'activities' must be a list.")

    with db_transaction() as conn:
        _ensure_student_exists(conn, student_id)

        if idempotency_key:
            existing = conn.execute(
                "SELECT * FROM learning_journeys WHERE idempotency_key = ?",
                (idempotency_key.strip(),),
            ).fetchone()
            if existing is not None:
                if existing["student_id"] != student_id:
                    raise ConflictError("idempotency_key is already used by another student.")
                acts = conn.execute(
                    "SELECT * FROM learning_journey_activities WHERE journey_id = ? ORDER BY sequence_number ASC",
                    (existing["id"],),
                ).fetchall()
                return _serialize_journey(existing, [_serialize_activity(a) for a in acts]), True

        goal_id = payload.get("goal_id")
        if goal_id is not None:
            goal_row = conn.execute(
                "SELECT id, student_id FROM learning_goals WHERE id = ?",
                (goal_id,),
            ).fetchone()
            if goal_row is None or goal_row["student_id"] != student_id:
                raise NotFoundError(f"Learning goal {goal_id} not found for student '{student_id}'.")

        journey_code = payload.get("journey_code") or f"jrn-{uuid.uuid4().hex[:12]}"
        if conn.execute("SELECT id FROM learning_journeys WHERE journey_code = ?", (journey_code,)).fetchone():
            raise ConflictError(f"Journey with journey_code '{journey_code}' already exists.")

        now = _utc_now()
        cursor = conn.execute(
            """
            INSERT INTO learning_journeys (
                journey_code, student_id, goal_id, title, description,
                status, version, idempotency_key, metadata_json, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?, ?, ?)
            """,
            (
                journey_code,
                student_id,
                goal_id,
                title.strip(),
                payload.get("description"),
                status,
                idempotency_key.strip() if isinstance(idempotency_key, str) else None,
                _dump_json(metadata),
                now,
                now,
            ),
        )
        journey_id = int(cursor.lastrowid)

        created_activities: list[dict[str, Any]] = []
        for idx, item in enumerate(activities_input, start=1):
            if not isinstance(item, dict):
                raise ValidationError("Each activity entry must be a JSON object.")
            created_activities.append(
                _insert_activity_row(
                    conn,
                    journey_id=journey_id,
                    student_id=student_id,
                    item=item,
                    default_seq=idx,
                )
            )

        _record_journey_history(
            conn,
            journey_id=journey_id,
            student_id=student_id,
            version=1,
            event_type="journey_created",
            previous_status=None,
            new_status=status,
            actor_type=actor_type,
            details={"activity_count": len(created_activities)},
        )

        row = conn.execute("SELECT * FROM learning_journeys WHERE id = ?", (journey_id,)).fetchone()
        return _serialize_journey(row, created_activities), False


def list_student_journeys(
    student_id: str,
    status: str | None = None,
    goal_id: int | None = None,
) -> list[dict[str, Any]]:
    if status is not None and status not in JOURNEY_STATUSES:
        raise ValidationError(f"Field 'status' must be one of {sorted(JOURNEY_STATUSES)}.")

    with db_session() as conn:
        _ensure_student_exists(conn, student_id)
        clauses = ["student_id = ?"]
        params: list[Any] = [student_id]
        if status is not None:
            clauses.append("status = ?")
            params.append(status)
        if goal_id is not None:
            clauses.append("goal_id = ?")
            params.append(goal_id)

        rows = conn.execute(
            f"""
            SELECT * FROM learning_journeys
            WHERE {' AND '.join(clauses)}
            ORDER BY updated_at DESC, id DESC
            """,
            tuple(params),
        ).fetchall()

        journeys = []
        for row in rows:
            counts = conn.execute(
                """
                SELECT
                    COUNT(*) AS total,
                    SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) AS completed,
                    SUM(CASE WHEN status = 'active' THEN 1 ELSE 0 END) AS active
                FROM learning_journey_activities
                WHERE journey_id = ?
                """,
                (row["id"],),
            ).fetchone()
            item = _serialize_journey(row)
            item["activity_summary"] = {
                "total": int(counts["total"] or 0),
                "completed": int(counts["completed"] or 0),
                "active": int(counts["active"] or 0),
            }
            journeys.append(item)
        return journeys


def get_journey_detail(journey_id: int, student_id: str | None = None) -> dict[str, Any]:
    with db_session() as conn:
        row = conn.execute("SELECT * FROM learning_journeys WHERE id = ?", (journey_id,)).fetchone()
        if row is None or (student_id is not None and row["student_id"] != student_id):
            raise NotFoundError(f"Learning journey {journey_id} not found.")
        acts = conn.execute(
            "SELECT * FROM learning_journey_activities WHERE journey_id = ? ORDER BY sequence_number ASC",
            (journey_id,),
        ).fetchall()
        return _serialize_journey(row, [_serialize_activity(a) for a in acts])


def _check_expected_version(row, expected_version: Any) -> None:
    if expected_version is None:
        return
    if not isinstance(expected_version, int) or isinstance(expected_version, bool):
        raise ValidationError("Field 'expected_version' must be an integer.")
    if row["version"] != expected_version:
        raise ConflictError(
            "Optimistic concurrency conflict: journey version has changed.",
            details={"expected_version": expected_version, "current_version": row["version"]},
        )


def update_journey(
    journey_id: int,
    payload: dict[str, Any],
    student_id: str | None = None,
    actor_type: str = "system",
) -> dict[str, Any]:
    with db_transaction() as conn:
        row = conn.execute("SELECT * FROM learning_journeys WHERE id = ?", (journey_id,)).fetchone()
        if row is None or (student_id is not None and row["student_id"] != student_id):
            raise NotFoundError(f"Learning journey {journey_id} not found.")

        _check_expected_version(row, payload.get("expected_version"))

        title = payload.get("title", row["title"])
        if not isinstance(title, str) or not title.strip():
            raise ValidationError("Field 'title' must be a non-empty string.")

        description = payload.get("description", row["description"])
        metadata = (
            payload["metadata"]
            if "metadata" in payload
            else _load_json(row["metadata_json"], {})
        )
        if not isinstance(metadata, dict):
            raise ValidationError("Field 'metadata' must be a JSON object.")

        new_version = int(row["version"]) + 1
        now = _utc_now()
        conn.execute(
            """
            UPDATE learning_journeys
            SET title = ?, description = ?, metadata_json = ?, version = ?, updated_at = ?
            WHERE id = ?
            """,
            (title.strip(), description, _dump_json(metadata), new_version, now, journey_id),
        )
        _record_journey_history(
            conn,
            journey_id=journey_id,
            student_id=row["student_id"],
            version=new_version,
            event_type="journey_updated",
            previous_status=row["status"],
            new_status=row["status"],
            actor_type=actor_type,
            details={"updated_fields": sorted(payload.keys())},
        )
        updated = conn.execute("SELECT * FROM learning_journeys WHERE id = ?", (journey_id,)).fetchone()
        acts = conn.execute(
            "SELECT * FROM learning_journey_activities WHERE journey_id = ? ORDER BY sequence_number ASC",
            (journey_id,),
        ).fetchall()
        return _serialize_journey(updated, [_serialize_activity(a) for a in acts])


def transition_journey_status(
    journey_id: int,
    *,
    target_status: str,
    allowed_from: frozenset[str],
    event_type: str,
    expected_version: int | None = None,
    reason: str | None = None,
    student_id: str | None = None,
    actor_type: str = "student",
) -> dict[str, Any]:
    with db_transaction() as conn:
        row = conn.execute("SELECT * FROM learning_journeys WHERE id = ?", (journey_id,)).fetchone()
        if row is None or (student_id is not None and row["student_id"] != student_id):
            raise NotFoundError(f"Learning journey {journey_id} not found.")

        _check_expected_version(row, expected_version)

        current_status = row["status"]
        if current_status not in allowed_from:
            raise ConflictError(
                f"Cannot transition journey from '{current_status}' to '{target_status}'."
            )

        new_version = int(row["version"]) + 1
        now = _utc_now()
        completed_at = now if target_status == "COMPLETED" else row["completed_at"]

        conn.execute(
            """
            UPDATE learning_journeys
            SET status = ?, version = ?, updated_at = ?, completed_at = ?
            WHERE id = ?
            """,
            (target_status, new_version, now, completed_at, journey_id),
        )
        _record_journey_history(
            conn,
            journey_id=journey_id,
            student_id=row["student_id"],
            version=new_version,
            event_type=event_type,
            previous_status=current_status,
            new_status=target_status,
            actor_type=actor_type,
            details={"reason": reason} if reason else {},
        )
        updated = conn.execute("SELECT * FROM learning_journeys WHERE id = ?", (journey_id,)).fetchone()
        acts = conn.execute(
            "SELECT * FROM learning_journey_activities WHERE journey_id = ? ORDER BY sequence_number ASC",
            (journey_id,),
        ).fetchall()
        return _serialize_journey(updated, [_serialize_activity(a) for a in acts])


def get_journey_history(journey_id: int, student_id: str | None = None) -> list[dict[str, Any]]:
    with db_session() as conn:
        row = conn.execute("SELECT * FROM learning_journeys WHERE id = ?", (journey_id,)).fetchone()
        if row is None or (student_id is not None and row["student_id"] != student_id):
            raise NotFoundError(f"Learning journey {journey_id} not found.")
        rows = conn.execute(
            "SELECT * FROM learning_journey_history WHERE journey_id = ? ORDER BY version DESC, id DESC",
            (journey_id,),
        ).fetchall()
        return [_serialize_history(r) for r in rows]


def add_journey_activity(
    journey_id: int,
    payload: dict[str, Any],
    student_id: str | None = None,
) -> dict[str, Any]:
    with db_transaction() as conn:
        row = conn.execute("SELECT * FROM learning_journeys WHERE id = ?", (journey_id,)).fetchone()
        if row is None or (student_id is not None and row["student_id"] != student_id):
            raise NotFoundError(f"Learning journey {journey_id} not found.")
        if row["status"] in {"COMPLETED", "CANCELLED"}:
            raise ConflictError(f"Cannot add activities to a {row['status']} journey.")
        return _insert_activity_row(
            conn,
            journey_id=journey_id,
            student_id=row["student_id"],
            item=payload,
        )


def list_journey_activities(journey_id: int, student_id: str | None = None) -> list[dict[str, Any]]:
    with db_session() as conn:
        row = conn.execute("SELECT * FROM learning_journeys WHERE id = ?", (journey_id,)).fetchone()
        if row is None or (student_id is not None and row["student_id"] != student_id):
            raise NotFoundError(f"Learning journey {journey_id} not found.")
        rows = conn.execute(
            "SELECT * FROM learning_journey_activities WHERE journey_id = ? ORDER BY sequence_number ASC",
            (journey_id,),
        ).fetchall()
        return [_serialize_activity(r) for r in rows]


def start_journey_activity(
    activity_id: int,
    student_id: str | None = None,
    activity_event_id: str | None = None,
) -> tuple[dict[str, Any], bool]:
    with db_transaction() as conn:
        act = conn.execute(
            "SELECT * FROM learning_journey_activities WHERE id = ?",
            (activity_id,),
        ).fetchone()
        if act is None or (student_id is not None and act["student_id"] != student_id):
            raise NotFoundError(f"Journey activity {activity_id} not found.")

        if activity_event_id and act["activity_event_id"] == activity_event_id and act["status"] in {"active", "completed"}:
            return _serialize_activity(act), True

        if act["status"] in {"completed", "skipped", "cancelled"}:
            raise ConflictError(f"Cannot start activity in '{act['status']}' status.")

        now = _utc_now()
        conn.execute(
            """
            UPDATE learning_journey_activities
            SET status = 'active',
                started_at = COALESCE(started_at, ?),
                activity_event_id = COALESCE(?, activity_event_id),
                updated_at = ?
            WHERE id = ?
            """,
            (now, activity_event_id, now, activity_id),
        )

        journey = conn.execute(
            "SELECT * FROM learning_journeys WHERE id = ?",
            (act["journey_id"],),
        ).fetchone()
        if journey is not None and journey["status"] == "CREATED":
            new_ver = int(journey["version"]) + 1
            conn.execute(
                "UPDATE learning_journeys SET status = 'ACTIVE', version = ?, updated_at = ? WHERE id = ?",
                (new_ver, now, journey["id"]),
            )
            _record_journey_history(
                conn,
                journey_id=journey["id"],
                student_id=journey["student_id"],
                version=new_ver,
                event_type="journey_started",
                previous_status="CREATED",
                new_status="ACTIVE",
                actor_type="student",
                details={"started_activity_id": activity_id},
            )

        updated = conn.execute(
            "SELECT * FROM learning_journey_activities WHERE id = ?",
            (activity_id,),
        ).fetchone()
        return _serialize_activity(updated), False


def complete_journey_activity(
    activity_id: int,
    payload: dict[str, Any] | None = None,
    student_id: str | None = None,
) -> tuple[dict[str, Any], bool]:
    payload = payload or {}
    activity_event_id = payload.get("activity_event_id")
    outcome = payload.get("outcome") if payload.get("outcome") is not None else {}
    if not isinstance(outcome, dict):
        raise ValidationError("Field 'outcome' must be a JSON object.")

    with db_transaction() as conn:
        act = conn.execute(
            "SELECT * FROM learning_journey_activities WHERE id = ?",
            (activity_id,),
        ).fetchone()
        if act is None or (student_id is not None and act["student_id"] != student_id):
            raise NotFoundError(f"Journey activity {activity_id} not found.")

        if activity_event_id and act["activity_event_id"] == activity_event_id and act["status"] == "completed":
            return _serialize_activity(act), True

        if act["status"] in {"skipped", "cancelled"}:
            raise ConflictError(f"Cannot complete activity in '{act['status']}' status.")

        now = _utc_now()
        conn.execute(
            """
            UPDATE learning_journey_activities
            SET status = 'completed',
                started_at = COALESCE(started_at, ?),
                completed_at = ?,
                activity_event_id = COALESCE(?, activity_event_id),
                outcome_json = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (now, now, activity_event_id, _dump_json(outcome), now, activity_id),
        )
        updated = conn.execute(
            "SELECT * FROM learning_journey_activities WHERE id = ?",
            (activity_id,),
        ).fetchone()
        return _serialize_activity(updated), False


def skip_journey_activity(
    activity_id: int,
    payload: dict[str, Any] | None = None,
    student_id: str | None = None,
) -> dict[str, Any]:
    payload = payload or {}
    reason = payload.get("reason")
    with db_transaction() as conn:
        act = conn.execute(
            "SELECT * FROM learning_journey_activities WHERE id = ?",
            (activity_id,),
        ).fetchone()
        if act is None or (student_id is not None and act["student_id"] != student_id):
            raise NotFoundError(f"Journey activity {activity_id} not found.")
        if act["status"] == "completed":
            raise ConflictError("Cannot skip an already completed activity.")

        now = _utc_now()
        outcome = {"reason": reason} if reason else _load_json(act["outcome_json"], {})
        conn.execute(
            """
            UPDATE learning_journey_activities
            SET status = 'skipped', outcome_json = ?, updated_at = ?
            WHERE id = ?
            """,
            (_dump_json(outcome), now, activity_id),
        )
        updated = conn.execute(
            "SELECT * FROM learning_journey_activities WHERE id = ?",
            (activity_id,),
        ).fetchone()
        return _serialize_activity(updated)
