"""Student learning data backup export and SHA-256 checksum service."""

import hashlib
import json
import uuid
from datetime import datetime, timezone
from config import Config
from database import db_session, db_transaction
from services.recommendation_service import generate_student_recommendations


def compute_backup_checksum(payload):
    """Compute a deterministic SHA-256 hex digest for a backup payload dict."""
    canonical = json.dumps(
        payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def export_student_backup(db_path, student_id, record_history=True):
    """Export all learning data belonging strictly to student_id."""
    if not isinstance(student_id, str) or not student_id.strip():
        raise ValueError("'student_id' must be a non-empty string")
    student_id = student_id.strip()

    backup_id = f"bkp_{uuid.uuid4().hex}"
    exported_at = datetime.now(timezone.utc).isoformat()

    with db_session(db_path) as conn:
        conn.execute("BEGIN;")
        try:
            progress_rows = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT lesson_id, status, completion_percent, revision_count,
                           last_accessed_at, sync_event_id, created_at, updated_at
                    FROM learning_progress
                    WHERE student_id = ?
                    ORDER BY lesson_id ASC;
                    """,
                    (student_id,),
                ).fetchall()
            ]

            attempt_rows = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT lesson_id, quiz_id, score, total_questions, answers_json,
                           attempted_at, sync_event_id, created_at, updated_at
                    FROM quiz_attempts
                    WHERE student_id = ?
                    ORDER BY attempted_at ASC, id ASC;
                    """,
                    (student_id,),
                ).fetchall()
            ]

            response_rows = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT qa.sync_event_id AS attempt_sync_event_id,
                           qr.question_id, qr.selected_option, qr.is_correct, qr.created_at
                    FROM quiz_responses qr
                    JOIN quiz_attempts qa ON qa.id = qr.attempt_id
                    WHERE qa.student_id = ?
                    ORDER BY qr.id ASC;
                    """,
                    (student_id,),
                ).fetchall()
            ]

            event_rows = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT event_id, event_type, entity_type, entity_id, payload_json,
                           client_timestamp, sync_status, conflict_reason, created_at, updated_at
                    FROM activity_events
                    WHERE student_id = ?
                    ORDER BY id ASC;
                    """,
                    (student_id,),
                ).fetchall()
            ]

            note_rows = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT lesson_id, title, body, language, sync_event_id,
                           created_at, updated_at
                    FROM notes
                    WHERE student_id = ?
                    ORDER BY id ASC;
                    """,
                    (student_id,),
                ).fetchall()
            ]

            rec_snapshot = generate_student_recommendations(
                conn, student_id, getattr(Config, "REVISION_SCORE_THRESHOLD", 60.0)
            )
        finally:
            if conn.in_transaction:
                conn.rollback()

    record_counts = {
        "learning_progress": len(progress_rows),
        "quiz_attempts": len(attempt_rows),
        "quiz_responses": len(response_rows),
        "activity_events": len(event_rows),
        "notes": len(note_rows),
        "recommendations_snapshot": len(rec_snapshot["recommendations"]),
    }

    payload = {
        "format_version": Config.BACKUP_FORMAT_VERSION,
        "schema_version": Config.SCHEMA_VERSION,
        "backup_id": backup_id,
        "student_id": student_id,
        "exported_at": exported_at,
        "record_counts": record_counts,
        "data": {
            "learning_progress": progress_rows,
            "quiz_attempts": attempt_rows,
            "quiz_responses": response_rows,
            "activity_events": event_rows,
            "notes": note_rows,
            "recommendations_snapshot": rec_snapshot["recommendations"],
        },
    }

    checksum = compute_backup_checksum(payload)

    if record_history:
        with db_transaction(db_path, immediate=True) as conn:
            conn.execute(
                """
                INSERT INTO backup_history (
                    backup_id, student_id, created_at, format_version,
                    schema_version, record_counts_json, checksum_sha256, status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, 'created');
                """,
                (
                    backup_id,
                    student_id,
                    exported_at,
                    Config.BACKUP_FORMAT_VERSION,
                    Config.SCHEMA_VERSION,
                    json.dumps(record_counts),
                    checksum,
                ),
            )

    return {
        "metadata": {
            "backup_id": backup_id,
            "format_version": Config.BACKUP_FORMAT_VERSION,
            "schema_version": Config.SCHEMA_VERSION,
            "student_id": student_id,
            "exported_at": exported_at,
            "record_counts": record_counts,
        },
        "checksum": checksum,
        "payload": payload,
    }
