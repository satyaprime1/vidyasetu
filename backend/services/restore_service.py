"""Safe student data backup validation, merge, and restoration service."""

import hmac
import json
import uuid
from datetime import datetime, timezone
from config import Config
from database import db_transaction
from services.backup_service import compute_backup_checksum

REQUIRED_DATA_LISTS = (
    "learning_progress",
    "quiz_attempts",
    "quiz_responses",
    "activity_events",
    "notes",
)


class BackupValidationError(ValueError):
    """Raised when a backup bundle fails structural, version, ownership, or checksum checks."""


def _parse_iso(ts):
    if not isinstance(ts, str) or not ts.strip():
        return None
    normalized = ts.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(normalized)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        return None


def validate_backup_bundle(backup_bundle, expected_student_id=None):
    """Validate structure, version, ownership, and SHA-256 checksum of a backup."""
    if not isinstance(backup_bundle, dict):
        raise BackupValidationError("Backup bundle must be a JSON object")

    checksum = backup_bundle.get("checksum")
    payload = backup_bundle.get("payload")
    if not isinstance(checksum, str) or len(checksum) != 64:
        raise BackupValidationError("Backup 'checksum' must be a 64-char SHA-256 hex digest")
    if not isinstance(payload, dict):
        raise BackupValidationError("Backup 'payload' must be a JSON object")

    fmt_ver = payload.get("format_version")
    if fmt_ver not in Config.SUPPORTED_BACKUP_VERSIONS:
        raise BackupValidationError(f"Unsupported backup format_version: {fmt_ver}")

    schema_ver = payload.get("schema_version")
    if schema_ver not in Config.SUPPORTED_SCHEMA_VERSIONS:
        raise BackupValidationError(f"Unsupported backup schema_version: {schema_ver}")

    student_id = payload.get("student_id")
    if not isinstance(student_id, str) or not student_id.strip():
        raise BackupValidationError("Backup payload missing valid 'student_id'")
    student_id = student_id.strip()

    if expected_student_id is not None and student_id != expected_student_id.strip():
        raise BackupValidationError(
            "Cross-student restore rejected: backup student_id does not match target student"
        )

    expected_checksum = compute_backup_checksum(payload)
    if not hmac.compare_digest(checksum.lower(), expected_checksum.lower()):
        raise BackupValidationError("Backup checksum mismatch; data may be corrupted or tampered")

    data = payload.get("data")
    if not isinstance(data, dict):
        raise BackupValidationError("Backup payload missing 'data' object")

    for key in REQUIRED_DATA_LISTS:
        if not isinstance(data.get(key), list):
            raise BackupValidationError(f"Backup 'data.{key}' must be a list")

    return {
        "valid": True,
        "backup_id": payload.get("backup_id"),
        "student_id": student_id,
        "format_version": fmt_ver,
        "schema_version": schema_ver,
        "checksum": checksum,
        "record_counts": payload.get("record_counts", {}),
    }


def restore_student_backup(
    db_path, backup_bundle, expected_student_id=None, dry_run=False
):
    """Atomically validate and merge-restore a student's backup into SQLite."""
    meta = validate_backup_bundle(backup_bundle, expected_student_id=expected_student_id)
    payload = backup_bundle["payload"]
    student_id = meta["student_id"]
    data = payload["data"]

    counts = {"imported": 0, "skipped": 0, "conflicting": 0, "rejected": 0}
    details = {"conflicts": [], "rejected": []}

    with db_transaction(db_path, immediate=True) as conn:
        valid_lessons = {
            r["id"] for r in conn.execute("SELECT id FROM lessons;").fetchall()
        }
        valid_quizzes = {
            r["id"] for r in conn.execute("SELECT id FROM quizzes;").fetchall()
        }
        valid_questions = {
            r["id"] for r in conn.execute("SELECT id FROM quiz_questions;").fetchall()
        }

        # 1. Quiz Attempts (restore first so progress and responses can reference them)
        existing_attempts = {
            r["sync_event_id"]: r["id"]
            for r in conn.execute(
                "SELECT id, sync_event_id FROM quiz_attempts;"
            ).fetchall()
        }
        for idx, item in enumerate(data["quiz_attempts"]):
            if not isinstance(item, dict):
                counts["rejected"] += 1
                details["rejected"].append({"entity": "quiz_attempts", "index": idx, "reason": "Malformed object"})
                continue
            lid = item.get("lesson_id")
            qid = item.get("quiz_id")
            sync_eid = item.get("sync_event_id")
            score = item.get("score")
            total_q = item.get("total_questions")
            if (
                not isinstance(sync_eid, str)
                or not sync_eid.strip()
                or not isinstance(lid, int)
                or lid not in valid_lessons
                or (qid is not None and qid not in valid_quizzes)
                or not isinstance(score, int)
                or score < 0
                or not isinstance(total_q, int)
                or total_q <= 0
            ):
                counts["rejected"] += 1
                details["rejected"].append({"entity": "quiz_attempts", "index": idx, "reason": "Invalid fields or missing foreign key"})
                continue

            if sync_eid in existing_attempts:
                counts["skipped"] += 1
                continue

            cur = conn.execute(
                """
                INSERT INTO quiz_attempts (
                    student_id, lesson_id, quiz_id, score, total_questions,
                    answers_json, attempted_at, sync_event_id
                )
                VALUES (?, ?, ?, ?, ?, ?, COALESCE(?, CURRENT_TIMESTAMP), ?);
                """,
                (
                    student_id,
                    lid,
                    qid,
                    score,
                    total_q,
                    item.get("answers_json"),
                    item.get("attempted_at"),
                    sync_eid,
                ),
            )
            existing_attempts[sync_eid] = cur.lastrowid
            counts["imported"] += 1

        # 2. Quiz Responses
        existing_responses = {
            (r["attempt_id"], r["question_id"])
            for r in conn.execute(
                "SELECT attempt_id, question_id FROM quiz_responses;"
            ).fetchall()
        }
        for idx, item in enumerate(data["quiz_responses"]):
            if not isinstance(item, dict):
                counts["rejected"] += 1
                details["rejected"].append({"entity": "quiz_responses", "index": idx, "reason": "Malformed object"})
                continue
            att_sync_id = item.get("attempt_sync_event_id")
            q_id = item.get("question_id")
            selected = item.get("selected_option")
            is_corr = item.get("is_correct")
            attempt_id = existing_attempts.get(att_sync_id)
            if (
                attempt_id is None
                or not isinstance(q_id, int)
                or q_id not in valid_questions
                or not isinstance(selected, str)
                or is_corr not in (0, 1)
            ):
                counts["rejected"] += 1
                details["rejected"].append({"entity": "quiz_responses", "index": idx, "reason": "Missing attempt/question FK or invalid fields"})
                continue
            if (attempt_id, q_id) in existing_responses:
                counts["skipped"] += 1
                continue
            conn.execute(
                "INSERT INTO quiz_responses (attempt_id, question_id, selected_option, is_correct) "
                "VALUES (?, ?, ?, ?);",
                (attempt_id, q_id, selected, is_corr),
            )
            existing_responses.add((attempt_id, q_id))
            counts["imported"] += 1

        # 3. Learning Progress
        existing_progress = {
            r["lesson_id"]: dict(r)
            for r in conn.execute(
                "SELECT lesson_id, status, completion_percent, last_accessed_at, sync_event_id "
                "FROM learning_progress WHERE student_id = ?;",
                (student_id,),
            ).fetchall()
        }
        for idx, item in enumerate(data["learning_progress"]):
            if not isinstance(item, dict):
                counts["rejected"] += 1
                details["rejected"].append({"entity": "learning_progress", "index": idx, "reason": "Malformed object"})
                continue
            lid = item.get("lesson_id")
            status = item.get("status")
            comp = item.get("completion_percent", 0)
            rev_cnt = item.get("revision_count", 0)
            sync_eid = item.get("sync_event_id")
            last_acc = item.get("last_accessed_at")
            if (
                not isinstance(lid, int)
                or lid not in valid_lessons
                or status not in ("not_started", "in_progress", "completed")
                or not isinstance(comp, int)
                or not (0 <= comp <= 100)
                or not isinstance(sync_eid, str)
                or not sync_eid.strip()
            ):
                counts["rejected"] += 1
                details["rejected"].append({"entity": "learning_progress", "index": idx, "reason": "Invalid fields or missing lesson_id"})
                continue

            cur_row = existing_progress.get(lid)
            if cur_row is not None:
                if cur_row["sync_event_id"] == sync_eid:
                    counts["skipped"] += 1
                    continue
                cur_dt = _parse_iso(cur_row.get("last_accessed_at"))
                inc_dt = _parse_iso(last_acc)
                if cur_dt is not None and (inc_dt is None or inc_dt <= cur_dt):
                    counts["conflicting"] += 1
                    details["conflicts"].append(
                        {
                            "entity": "learning_progress",
                            "lesson_id": lid,
                            "reason": "Existing progress is newer or equal",
                            "resolution": "preserved_existing",
                        }
                    )
                    continue
                conn.execute(
                    """
                    UPDATE learning_progress
                    SET status = ?, completion_percent = ?, revision_count = MAX(revision_count, ?),
                        last_accessed_at = ?, sync_event_id = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE student_id = ? AND lesson_id = ?;
                    """,
                    (status, comp, rev_cnt, last_acc, sync_eid, student_id, lid),
                )
                counts["imported"] += 1
            else:
                conn.execute(
                    """
                    INSERT INTO learning_progress (
                        student_id, lesson_id, status, completion_percent,
                        revision_count, last_accessed_at, sync_event_id
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?);
                    """,
                    (student_id, lid, status, comp, rev_cnt, last_acc, sync_eid),
                )
                existing_progress[lid] = {"sync_event_id": sync_eid, "last_accessed_at": last_acc}
                counts["imported"] += 1

        # 4. Activity Events
        existing_events = {
            r["event_id"]: dict(r)
            for r in conn.execute(
                "SELECT event_id, entity_type, entity_id, payload_json FROM activity_events;"
            ).fetchall()
        }
        for idx, item in enumerate(data["activity_events"]):
            if not isinstance(item, dict):
                counts["rejected"] += 1
                details["rejected"].append({"entity": "activity_events", "index": idx, "reason": "Malformed object"})
                continue
            eid = item.get("event_id")
            etype = item.get("event_type")
            ent_type = item.get("entity_type")
            ent_id = item.get("entity_id")
            cts = item.get("client_timestamp")
            if (
                not isinstance(eid, str)
                or not eid.strip()
                or not isinstance(etype, str)
                or not isinstance(ent_type, str)
                or not isinstance(ent_id, str)
                or _parse_iso(cts) is None
            ):
                counts["rejected"] += 1
                details["rejected"].append({"entity": "activity_events", "index": idx, "reason": "Invalid event fields"})
                continue

            if eid in existing_events:
                stored = existing_events[eid]
                if (
                    stored["entity_type"] == ent_type
                    and stored["entity_id"] == ent_id
                    and (stored["payload_json"] or "{}") == (item.get("payload_json") or "{}")
                ):
                    counts["skipped"] += 1
                else:
                    counts["conflicting"] += 1
                    details["conflicts"].append(
                        {
                            "entity": "activity_events",
                            "event_id": eid,
                            "reason": "Conflicting payload for existing event_id",
                            "resolution": "preserved_existing",
                        }
                    )
                continue

            conn.execute(
                """
                INSERT INTO activity_events (
                    event_id, student_id, event_type, entity_type, entity_id,
                    payload_json, client_timestamp, sync_status, conflict_reason
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    eid,
                    student_id,
                    etype,
                    ent_type,
                    ent_id,
                    item.get("payload_json"),
                    cts,
                    item.get("sync_status", "synced"),
                    item.get("conflict_reason"),
                ),
            )
            existing_events[eid] = {"entity_type": ent_type, "entity_id": ent_id, "payload_json": item.get("payload_json")}
            counts["imported"] += 1

        # 5. Notes
        existing_notes = {
            r["sync_event_id"]
            for r in conn.execute("SELECT sync_event_id FROM notes;").fetchall()
        }
        for idx, item in enumerate(data["notes"]):
            if not isinstance(item, dict):
                counts["rejected"] += 1
                details["rejected"].append({"entity": "notes", "index": idx, "reason": "Malformed object"})
                continue
            lid = item.get("lesson_id")
            title = item.get("title")
            body = item.get("body")
            lang = item.get("language", "en")
            sync_eid = item.get("sync_event_id")
            if (
                not isinstance(title, str)
                or not title.strip()
                or not isinstance(body, str)
                or not body.strip()
                or lang not in ("en", "te", "bilingual")
                or not isinstance(sync_eid, str)
                or not sync_eid.strip()
                or (lid is not None and lid not in valid_lessons)
            ):
                counts["rejected"] += 1
                details["rejected"].append({"entity": "notes", "index": idx, "reason": "Invalid note fields or missing lesson_id"})
                continue

            if sync_eid in existing_notes:
                counts["skipped"] += 1
                continue

            conn.execute(
                "INSERT INTO notes (student_id, lesson_id, title, body, language, sync_event_id) "
                "VALUES (?, ?, ?, ?, ?, ?);",
                (student_id, lid, title, body, lang, sync_eid),
            )
            existing_notes.add(sync_eid)
            counts["imported"] += 1

        if dry_run:
            conn.rollback()
            return {
                "status": "dry_run",
                "dry_run": True,
                "student_id": student_id,
                "backup_id": meta["backup_id"],
                "counts": counts,
                "details": details,
            }

        history_id = f"rst_{uuid.uuid4().hex}"
        conn.execute(
            """
            INSERT INTO backup_history (
                backup_id, student_id, created_at, format_version,
                schema_version, record_counts_json, checksum_sha256, status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, 'restored');
            """,
            (
                history_id,
                student_id,
                datetime.now(timezone.utc).isoformat(),
                meta["format_version"],
                meta["schema_version"],
                json.dumps(counts),
                meta["checksum"],
            ),
        )

    return {
        "status": "restored",
        "dry_run": False,
        "student_id": student_id,
        "backup_id": meta["backup_id"],
        "counts": counts,
        "details": details,
    }
