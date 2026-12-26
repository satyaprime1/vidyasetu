"""Cross-device student learning data export service with deterministic SHA-256 checksum."""

import hashlib
import json
import uuid
from datetime import datetime, timezone
from config import Config
from database import db_session


class ExportSizeLimitError(ValueError):
    """Raised when an exported student package exceeds MAX_PORTABILITY_EXPORT_BYTES."""


def compute_portability_checksum(format_version, schema_version, student_id, data_section):
    """Compute SHA-256 over stable content fields (excluding variable export metadata)."""
    canonical = {
        "format_version": format_version,
        "schema_version": schema_version,
        "student_id": student_id,
        "data": data_section,
    }
    serialized = json.dumps(
        canonical, sort_keys=True, ensure_ascii=False, separators=(",", ":")
    )
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def export_student_portability_package(db_path, student_id, max_export_bytes=None):
    """Export a portable, cross-device student learning package from SQLite."""
    if not isinstance(student_id, str) or not student_id.strip():
        raise ValueError("'student_id' must be a non-empty string")
    student_id = student_id.strip()

    limit_bytes = (
        int(max_export_bytes)
        if max_export_bytes is not None
        else int(getattr(Config, "MAX_PORTABILITY_EXPORT_BYTES", 10 * 1024 * 1024))
    )

    with db_session(db_path) as conn:
        conn.execute("BEGIN;")
        try:
            progress_rows = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT
                        lp.id AS source_id,
                        l.lesson_code,
                        lp.status,
                        lp.completion_percent,
                        lp.revision_count,
                        lp.last_accessed_at,
                        lp.sync_event_id,
                        qa.sync_event_id AS verified_attempt_sync_event_id,
                        lp.created_at,
                        lp.updated_at
                    FROM learning_progress lp
                    JOIN lessons l ON l.id = lp.lesson_id
                    LEFT JOIN quiz_attempts qa ON qa.id = lp.verified_quiz_attempt_id
                    WHERE lp.student_id = ?
                    ORDER BY l.lesson_code ASC, lp.id ASC;
                    """,
                    (student_id,),
                ).fetchall()
            ]

            attempt_rows = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT
                        qa.id AS source_id,
                        l.lesson_code,
                        qa.score,
                        qa.total_questions,
                        qa.answers_json,
                        qa.attempted_at,
                        qa.sync_event_id,
                        qa.created_at,
                        qa.updated_at
                    FROM quiz_attempts qa
                    JOIN lessons l ON l.id = qa.lesson_id
                    WHERE qa.student_id = ?
                    ORDER BY qa.sync_event_id ASC, qa.id ASC;
                    """,
                    (student_id,),
                ).fetchall()
            ]

            # Never export quiz_questions.correct_option
            response_rows = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT
                        qr.id AS source_id,
                        qa.sync_event_id AS attempt_sync_event_id,
                        l.lesson_code,
                        qq.question_text,
                        qr.selected_option,
                        qr.is_correct,
                        qr.created_at
                    FROM quiz_responses qr
                    JOIN quiz_attempts qa ON qa.id = qr.attempt_id
                    JOIN quiz_questions qq ON qq.id = qr.question_id
                    JOIN quizzes q ON q.id = qq.quiz_id
                    JOIN lessons l ON l.id = q.lesson_id
                    WHERE qa.student_id = ?
                    ORDER BY qa.sync_event_id ASC, qq.question_text ASC, qr.id ASC;
                    """,
                    (student_id,),
                ).fetchall()
            ]

            event_rows = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT
                        id AS source_id,
                        event_id,
                        event_type,
                        entity_type,
                        entity_id,
                        payload_json,
                        payload_hash,
                        client_timestamp,
                        sync_status,
                        lifecycle_state,
                        processing_attempts,
                        conflict_reason,
                        created_at,
                        updated_at
                    FROM activity_events
                    WHERE student_id = ?
                    ORDER BY event_id ASC, id ASC;
                    """,
                    (student_id,),
                ).fetchall()
            ]

            note_rows = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT
                        n.id AS source_id,
                        l.lesson_code,
                        n.title,
                        n.body,
                        n.language,
                        n.sync_event_id,
                        n.created_at,
                        n.updated_at
                    FROM notes n
                    LEFT JOIN lessons l ON l.id = n.lesson_id
                    WHERE n.student_id = ?
                    ORDER BY n.sync_event_id ASC, n.id ASC;
                    """,
                    (student_id,),
                ).fetchall()
            ]
        finally:
            if conn.in_transaction:
                conn.rollback()

    revision_activity = [
        {
            "lesson_code": r["lesson_code"],
            "revision_count": r["revision_count"],
            "last_accessed_at": r["last_accessed_at"],
        }
        for r in progress_rows
        if r["revision_count"] > 0
    ]

    data_section = {
        "learning_progress": progress_rows,
        "quiz_attempts": attempt_rows,
        "quiz_responses": response_rows,
        "activity_events": event_rows,
        "revision_activity": revision_activity,
        "notes": note_rows,
    }

    record_counts = {k: len(v) for k, v in data_section.items()}
    fmt_ver = Config.PORTABILITY_FORMAT_VERSION
    schema_ver = Config.SCHEMA_VERSION
    checksum = compute_portability_checksum(fmt_ver, schema_ver, student_id, data_section)

    package = {
        "format_version": fmt_ver,
        "schema_version": schema_ver,
        "backup_id": f"port_{uuid.uuid4().hex}",
        "student_id": student_id,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "record_counts": record_counts,
        "checksum": checksum,
        "data": data_section,
    }

    serialized_bytes = len(json.dumps(package, ensure_ascii=False).encode("utf-8"))
    if serialized_bytes > limit_bytes:
        raise ExportSizeLimitError(
            f"Export package size ({serialized_bytes} bytes) exceeds limit ({limit_bytes} bytes)"
        )

    return package
