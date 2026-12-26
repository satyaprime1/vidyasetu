"""Reusable service for offline lesson content versioning and incremental sync."""

import hashlib
import json
from datetime import datetime, timezone


def compute_lesson_content_hash(lesson_row):
    """Return a deterministic SHA-256 hex digest of stable lesson content fields."""
    canonical = {
        "lesson_code": lesson_row["lesson_code"],
        "subject": lesson_row["subject"],
        "grade": lesson_row["grade"],
        "title": lesson_row["title"],
        "telugu_title": lesson_row["telugu_title"],
        "summary": lesson_row["summary"],
        "content_en": lesson_row["content_en"],
        "content_te": lesson_row["content_te"],
        "version": lesson_row["version"],
    }
    serialized = json.dumps(
        canonical, sort_keys=True, ensure_ascii=False, separators=(",", ":")
    )
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def serialize_lesson_for_sync(row):
    """Serialize a joined lesson row for incremental download."""
    has_en = bool(row["content_en"] and str(row["content_en"]).strip())
    has_te = bool(row["content_te"] and str(row["content_te"]).strip())
    if has_en and has_te:
        language = "bilingual"
    elif has_te:
        language = "te"
    else:
        language = "en"

    return {
        "id": row["lesson_pk"],
        "lesson_code": row["lesson_code"],
        "subject": row["subject"],
        "class": row["grade"],
        "title": row["title"],
        "telugu_title": row["telugu_title"],
        "summary": row["summary"],
        "content_en": row["content_en"],
        "content_te": row["content_te"],
        "version": row["lesson_version"],
        "language": language,
        "content_available": {"en": has_en, "te": has_te},
    }


def build_sync_manifest(conn):
    """Build the current lesson synchronization manifest from SQLite."""
    conn.execute("BEGIN;")
    try:
        row = conn.execute(
            """
            SELECT
                COALESCE((SELECT MAX(version) FROM lesson_change_log), 0) AS current_version,
                (SELECT COUNT(*) FROM lessons) AS total_lessons;
            """
        ).fetchone()
    finally:
        if conn.in_transaction:
            conn.rollback()

    return {
        "success": True,
        "current_version": row["current_version"],
        "total_lessons": row["total_lessons"],
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


def build_incremental_changes(conn, since_version, limit):
    """Build paginated incremental lesson changes after since_version."""
    conn.execute("BEGIN;")
    try:
        current_version = conn.execute(
            "SELECT COALESCE(MAX(version), 0) AS v FROM lesson_change_log;"
        ).fetchone()["v"]

        rows = conn.execute(
            """
            SELECT
                lcl.version AS change_version,
                lcl.lesson_id AS target_lesson_id,
                lcl.operation AS operation,
                lcl.changed_at AS changed_at,
                l.id AS lesson_pk,
                l.lesson_code AS lesson_code,
                l.subject AS subject,
                l.grade AS grade,
                l.title AS title,
                l.telugu_title AS telugu_title,
                l.summary AS summary,
                l.content_en AS content_en,
                l.content_te AS content_te,
                l.version AS lesson_version
            FROM lesson_change_log lcl
            LEFT JOIN lessons l ON l.id = lcl.lesson_id
            WHERE lcl.version > ?
            ORDER BY lcl.version ASC
            LIMIT ?;
            """,
            (since_version, limit + 1),
        ).fetchall()
    finally:
        if conn.in_transaction:
            conn.rollback()

    has_more = len(rows) > limit
    page_rows = rows[:limit]

    changes = []
    for row in page_rows:
        if row["operation"] == "delete" or row["lesson_pk"] is None:
            changes.append(
                {
                    "version": row["change_version"],
                    "lesson_id": row["target_lesson_id"],
                    "operation": "delete",
                    "content_hash": None,
                    "changed_at": row["changed_at"],
                }
            )
        else:
            lesson_payload = serialize_lesson_for_sync(row)
            content_hash = compute_lesson_content_hash(
                {
                    "lesson_code": row["lesson_code"],
                    "subject": row["subject"],
                    "grade": row["grade"],
                    "title": row["title"],
                    "telugu_title": row["telugu_title"],
                    "summary": row["summary"],
                    "content_en": row["content_en"],
                    "content_te": row["content_te"],
                    "version": row["lesson_version"],
                }
            )
            changes.append(
                {
                    "version": row["change_version"],
                    "lesson_id": row["target_lesson_id"],
                    "operation": "upsert",
                    "content_hash": content_hash,
                    "lesson": lesson_payload,
                    "changed_at": row["changed_at"],
                }
            )

    next_cursor = page_rows[-1]["change_version"] if page_rows else since_version

    return {
        "success": True,
        "changes": changes,
        "next_cursor": next_cursor,
        "current_version": current_version,
        "has_more": has_more,
    }
