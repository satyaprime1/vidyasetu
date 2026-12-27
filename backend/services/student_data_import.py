"""Cross-device student data import, parent-child mapping, dry-run preview, and audit trail."""

import hmac
import json
import sqlite3
from datetime import datetime, timezone
from config import Config
from database import db_session, db_transaction
from services.student_data_export import compute_portability_checksum

REQUIRED_PORTABILITY_LISTS = (
    "learning_progress",
    "quiz_attempts",
    "quiz_responses",
    "activity_events",
    "notes",
)


class PortabilityValidationError(ValueError):
    """Raised when a portability package fails format, version, ownership, or checksum checks."""


class DuplicatePortabilityPackageError(ValueError):
    """Raised when the exact same backup_id or package checksum has already been imported."""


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


def validate_portability_package(package, target_student_id=None):
    """Validate structure, version, ownership, and SHA-256 checksum of an export package."""
    if not isinstance(package, dict):
        raise PortabilityValidationError("Package must be a JSON object")

    fmt_ver = package.get("format_version")
    if fmt_ver not in Config.SUPPORTED_PORTABILITY_VERSIONS:
        raise PortabilityValidationError(f"Unsupported portability format_version: {fmt_ver}")

    schema_ver = package.get("schema_version")
    if schema_ver not in Config.SUPPORTED_SCHEMA_VERSIONS:
        raise PortabilityValidationError(f"Unsupported schema_version: {schema_ver}")

    backup_id = package.get("backup_id")
    if not isinstance(backup_id, str) or not backup_id.strip():
        raise PortabilityValidationError("Package missing valid 'backup_id'")

    student_id = package.get("student_id")
    if not isinstance(student_id, str) or not student_id.strip():
        raise PortabilityValidationError("Package missing valid 'student_id'")
    student_id = student_id.strip()

    if target_student_id is not None and student_id != target_student_id.strip():
        raise PortabilityValidationError(
            "Cross-student import rejected: package student_id does not match target student"
        )

    checksum = package.get("checksum")
    if not isinstance(checksum, str) or len(checksum) != 64:
        raise PortabilityValidationError("Package 'checksum' must be a 64-char SHA-256 hex digest")

    data_section = package.get("data")
    if not isinstance(data_section, dict):
        raise PortabilityValidationError("Package missing 'data' object")

    for key in REQUIRED_PORTABILITY_LISTS:
        if not isinstance(data_section.get(key), list):
            raise PortabilityValidationError(f"Package 'data.{key}' must be a list")

    expected_checksum = compute_portability_checksum(
        fmt_ver, schema_ver, student_id, data_section
    )
    if not hmac.compare_digest(checksum.lower(), expected_checksum.lower()):
        raise PortabilityValidationError("Package checksum mismatch; data may be corrupted or tampered")

    return {
        "valid": True,
        "backup_id": backup_id.strip(),
        "student_id": student_id,
        "format_version": fmt_ver,
        "schema_version": schema_ver,
        "checksum": checksum,
    }


def _plan_or_apply_import(conn, package, meta, apply=False):
    """Execute deterministic cross-device mapping and merge inside an active connection."""
    student_id = meta["student_id"]
    backup_id = meta["backup_id"]
    checksum = meta["checksum"]
    data = package["data"]

    # Check if this exact package was already imported
    already_imported = (
        conn.execute(
            "SELECT 1 FROM student_data_imports WHERE backup_id = ? OR (student_id = ? AND package_checksum = ?);",
            (backup_id, student_id, checksum),
        ).fetchone()
        is not None
    )
    if already_imported:
        raise DuplicatePortabilityPackageError(
            f"Package '{backup_id}' (or identical checksum) has already been imported for '{student_id}'"
        )

    # Map natural keys on target DB: lesson_code -> target lesson_id
    lesson_map = {
        r["lesson_code"]: r["id"]
        for r in conn.execute("SELECT id, lesson_code FROM lessons;").fetchall()
    }
    quiz_by_lesson = {
        r["lesson_id"]: r["id"]
        for r in conn.execute("SELECT id, lesson_id FROM quizzes;").fetchall()
    }
    question_map = {
        (r["lesson_code"], r["question_text"]): r["id"]
        for r in conn.execute(
            """
            SELECT qq.id, l.lesson_code, qq.question_text
            FROM quiz_questions qq
            JOIN quizzes q ON q.id = qq.quiz_id
            JOIN lessons l ON l.id = q.lesson_id;
            """
        ).fetchall()
    }

    counts = {"imported": 0, "skipped": 0, "conflicting": 0, "rejected": 0}
    record_logs = []
    conflicts = []
    invalid_records = []

    # 1. Quiz Attempts (map lesson_code -> target lesson_id & quiz_id)
    existing_attempts = {
        r["sync_event_id"]: r["id"]
        for r in conn.execute("SELECT id, sync_event_id FROM quiz_attempts;").fetchall()
    }
    for idx, item in enumerate(data["quiz_attempts"]):
        src_id = str(item.get("source_id", idx)) if isinstance(item, dict) else str(idx)
        if not isinstance(item, dict):
            counts["rejected"] += 1
            invalid_records.append({"table": "quiz_attempts", "source_id": src_id, "reason": "Malformed object"})
            record_logs.append(("quiz_attempts", src_id, None, "rejected"))
            continue

        lcode = item.get("lesson_code")
        sync_eid = item.get("sync_event_id")
        score = item.get("score")
        total_q = item.get("total_questions")
        target_lid = lesson_map.get(lcode)

        if (
            target_lid is None
            or not isinstance(sync_eid, str)
            or not sync_eid.strip()
            or not isinstance(score, int)
            or score < 0
            or not isinstance(total_q, int)
            or total_q <= 0
        ):
            counts["rejected"] += 1
            invalid_records.append({"table": "quiz_attempts", "source_id": src_id, "reason": "Missing target lesson_code or invalid fields"})
            record_logs.append(("quiz_attempts", src_id, None, "rejected"))
            continue

        if sync_eid in existing_attempts:
            counts["skipped"] += 1
            record_logs.append(("quiz_attempts", src_id, str(existing_attempts[sync_eid]), "skipped"))
            continue

        target_qid = quiz_by_lesson.get(target_lid)
        if apply:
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
                    target_lid,
                    target_qid,
                    score,
                    total_q,
                    item.get("answers_json"),
                    item.get("attempted_at"),
                    sync_eid,
                ),
            )
            target_att_id = cur.lastrowid
        else:
            target_att_id = f"preview_attempt_{idx}"
        existing_attempts[sync_eid] = target_att_id
        counts["imported"] += 1
        record_logs.append(("quiz_attempts", src_id, str(target_att_id), "imported"))

    # 2. Quiz Responses (map attempt_sync_event_id -> target attempt_id, (lesson_code, question_text) -> target question_id)
    existing_responses = {
        (r["attempt_id"], r["question_id"]): r["id"]
        for r in conn.execute("SELECT id, attempt_id, question_id FROM quiz_responses;").fetchall()
    }
    for idx, item in enumerate(data["quiz_responses"]):
        src_id = str(item.get("source_id", idx)) if isinstance(item, dict) else str(idx)
        if not isinstance(item, dict):
            counts["rejected"] += 1
            invalid_records.append({"table": "quiz_responses", "source_id": src_id, "reason": "Malformed object"})
            record_logs.append(("quiz_responses", src_id, None, "rejected"))
            continue

        att_sync = item.get("attempt_sync_event_id")
        target_att_id = existing_attempts.get(att_sync)
        target_q_id = question_map.get((item.get("lesson_code"), item.get("question_text")))
        selected = item.get("selected_option")
        is_corr = item.get("is_correct")

        if (
            target_att_id is None
            or target_q_id is None
            or not isinstance(selected, str)
            or is_corr not in (0, 1)
        ):
            counts["rejected"] += 1
            invalid_records.append({"table": "quiz_responses", "source_id": src_id, "reason": "Missing target attempt or question mapping"})
            record_logs.append(("quiz_responses", src_id, None, "rejected"))
            continue

        if (target_att_id, target_q_id) in existing_responses:
            counts["skipped"] += 1
            record_logs.append(("quiz_responses", src_id, str(existing_responses[(target_att_id, target_q_id)]), "skipped"))
            continue

        if apply:
            cur = conn.execute(
                "INSERT INTO quiz_responses (attempt_id, question_id, selected_option, is_correct) "
                "VALUES (?, ?, ?, ?);",
                (target_att_id, target_q_id, selected, is_corr),
            )
            target_resp_id = cur.lastrowid
        else:
            target_resp_id = f"preview_resp_{idx}"
        existing_responses[(target_att_id, target_q_id)] = target_resp_id
        counts["imported"] += 1
        record_logs.append(("quiz_responses", src_id, str(target_resp_id), "imported"))

    # 3. Learning Progress (map lesson_code -> target lesson_id & verified_attempt_sync_event_id -> target attempt_id)
    existing_progress = {
        r["lesson_id"]: dict(r)
        for r in conn.execute(
            "SELECT id, lesson_id, last_accessed_at, sync_event_id FROM learning_progress WHERE student_id = ?;",
            (student_id,),
        ).fetchall()
    }
    for idx, item in enumerate(data["learning_progress"]):
        src_id = str(item.get("source_id", idx)) if isinstance(item, dict) else str(idx)
        if not isinstance(item, dict):
            counts["rejected"] += 1
            invalid_records.append({"table": "learning_progress", "source_id": src_id, "reason": "Malformed object"})
            record_logs.append(("learning_progress", src_id, None, "rejected"))
            continue

        target_lid = lesson_map.get(item.get("lesson_code"))
        status = item.get("status")
        comp = item.get("completion_percent", 0)
        rev_cnt = item.get("revision_count", 0)
        sync_eid = item.get("sync_event_id")
        last_acc = item.get("last_accessed_at")
        ver_att_sync = item.get("verified_attempt_sync_event_id")
        target_ver_att_id = existing_attempts.get(ver_att_sync) if ver_att_sync else None
        if not isinstance(target_ver_att_id, int):
            target_ver_att_id = None

        if (
            target_lid is None
            or status not in ("not_started", "in_progress", "completed")
            or not isinstance(comp, int)
            or not (0 <= comp <= 100)
            or not isinstance(sync_eid, str)
            or not sync_eid.strip()
        ):
            counts["rejected"] += 1
            invalid_records.append({"table": "learning_progress", "source_id": src_id, "reason": "Missing target lesson_code or invalid fields"})
            record_logs.append(("learning_progress", src_id, None, "rejected"))
            continue

        cur_row = existing_progress.get(target_lid)
        if cur_row is not None:
            if cur_row["sync_event_id"] == sync_eid:
                counts["skipped"] += 1
                record_logs.append(("learning_progress", src_id, str(cur_row["id"]), "skipped"))
                continue
            cur_dt = _parse_iso(cur_row.get("last_accessed_at"))
            inc_dt = _parse_iso(last_acc)
            if cur_dt is not None and (inc_dt is None or inc_dt <= cur_dt):
                counts["conflicting"] += 1
                conflicts.append({"table": "learning_progress", "lesson_code": item.get("lesson_code"), "resolution": "preserved_existing"})
                record_logs.append(("learning_progress", src_id, str(cur_row["id"]), "conflicting"))
                continue
            if apply:
                conn.execute(
                    """
                    UPDATE learning_progress
                    SET status = ?, completion_percent = ?, revision_count = MAX(revision_count, ?),
                        last_accessed_at = ?, sync_event_id = ?,
                        verified_quiz_attempt_id = COALESCE(?, verified_quiz_attempt_id),
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?;
                    """,
                    (status, comp, rev_cnt, last_acc, sync_eid, target_ver_att_id, cur_row["id"]),
                )
            counts["imported"] += 1
            record_logs.append(("learning_progress", src_id, str(cur_row["id"]), "imported"))
        else:
            if apply:
                cur = conn.execute(
                    """
                    INSERT INTO learning_progress (
                        student_id, lesson_id, status, completion_percent,
                        revision_count, last_accessed_at, sync_event_id, verified_quiz_attempt_id
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (student_id, target_lid, status, comp, rev_cnt, last_acc, sync_eid, target_ver_att_id),
                )
                target_pid = cur.lastrowid
            else:
                target_pid = f"preview_prog_{idx}"
            existing_progress[target_lid] = {"id": target_pid, "sync_event_id": sync_eid, "last_accessed_at": last_acc}
            counts["imported"] += 1
            record_logs.append(("learning_progress", src_id, str(target_pid), "imported"))

    # 4. Activity Events
    existing_events = {
        r["event_id"]: dict(r)
        for r in conn.execute(
            "SELECT id, event_id, entity_type, entity_id, payload_json FROM activity_events;"
        ).fetchall()
    }
    for idx, item in enumerate(data["activity_events"]):
        src_id = str(item.get("source_id", idx)) if isinstance(item, dict) else str(idx)
        if not isinstance(item, dict):
            counts["rejected"] += 1
            invalid_records.append({"table": "activity_events", "source_id": src_id, "reason": "Malformed object"})
            record_logs.append(("activity_events", src_id, None, "rejected"))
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
            invalid_records.append({"table": "activity_events", "source_id": src_id, "reason": "Invalid event fields"})
            record_logs.append(("activity_events", src_id, None, "rejected"))
            continue

        if eid in existing_events:
            stored = existing_events[eid]
            if (
                stored["entity_type"] == ent_type
                and stored["entity_id"] == ent_id
                and (stored["payload_json"] or "{}") == (item.get("payload_json") or "{}")
            ):
                counts["skipped"] += 1
                record_logs.append(("activity_events", src_id, str(stored["id"]), "skipped"))
            else:
                counts["conflicting"] += 1
                conflicts.append({"table": "activity_events", "event_id": eid, "resolution": "preserved_existing"})
                record_logs.append(("activity_events", src_id, str(stored["id"]), "conflicting"))
            continue

        if apply:
            cur = conn.execute(
                """
                INSERT INTO activity_events (
                    event_id, student_id, event_type, entity_type, entity_id,
                    payload_json, payload_hash, client_timestamp, sync_status,
                    lifecycle_state, processing_attempts, conflict_reason
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    eid,
                    student_id,
                    etype,
                    ent_type,
                    ent_id,
                    item.get("payload_json"),
                    item.get("payload_hash"),
                    cts,
                    item.get("sync_status", "synced"),
                    item.get("lifecycle_state", "processed"),
                    item.get("processing_attempts", 1),
                    item.get("conflict_reason"),
                ),
            )
            target_eid = cur.lastrowid
        else:
            target_eid = f"preview_evt_{idx}"
        existing_events[eid] = {"id": target_eid, "entity_type": ent_type, "entity_id": ent_id, "payload_json": item.get("payload_json")}
        counts["imported"] += 1
        record_logs.append(("activity_events", src_id, str(target_eid), "imported"))

    # 5. Notes
    existing_notes = {
        r["sync_event_id"]: r["id"]
        for r in conn.execute("SELECT id, sync_event_id FROM notes;").fetchall()
    }
    for idx, item in enumerate(data["notes"]):
        src_id = str(item.get("source_id", idx)) if isinstance(item, dict) else str(idx)
        if not isinstance(item, dict):
            counts["rejected"] += 1
            invalid_records.append({"table": "notes", "source_id": src_id, "reason": "Malformed object"})
            record_logs.append(("notes", src_id, None, "rejected"))
            continue

        lcode = item.get("lesson_code")
        target_lid = lesson_map.get(lcode) if lcode is not None else None
        title = item.get("title")
        body = item.get("body")
        lang = item.get("language", "en")
        sync_eid = item.get("sync_event_id")

        if (
            (lcode is not None and target_lid is None)
            or not isinstance(title, str)
            or not title.strip()
            or not isinstance(body, str)
            or not body.strip()
            or lang not in ("en", "te", "bilingual")
            or not isinstance(sync_eid, str)
            or not sync_eid.strip()
        ):
            counts["rejected"] += 1
            invalid_records.append({"table": "notes", "source_id": src_id, "reason": "Missing target lesson_code or invalid fields"})
            record_logs.append(("notes", src_id, None, "rejected"))
            continue

        if sync_eid in existing_notes:
            counts["skipped"] += 1
            record_logs.append(("notes", src_id, str(existing_notes[sync_eid]), "skipped"))
            continue

        if apply:
            cur = conn.execute(
                "INSERT INTO notes (student_id, lesson_id, title, body, language, sync_event_id) "
                "VALUES (?, ?, ?, ?, ?, ?);",
                (student_id, target_lid, title, body, lang, sync_eid),
            )
            target_nid = cur.lastrowid
        else:
            target_nid = f"preview_note_{idx}"
        existing_notes[sync_eid] = target_nid
        counts["imported"] += 1
        record_logs.append(("notes", src_id, str(target_nid), "imported"))

    return counts, record_logs, conflicts, invalid_records


def preview_student_import(db_path, package, target_student_id=None):
    """Validate and preview an import without modifying SQLite."""
    meta = validate_portability_package(package, target_student_id=target_student_id)
    est_bytes = len(json.dumps(package, ensure_ascii=False).encode("utf-8"))

    with db_session(db_path) as conn:
        conn.execute("BEGIN;")
        try:
            counts, _logs, conflicts, invalid_records = _plan_or_apply_import(
                conn, package, meta, apply=False
            )
        finally:
            if conn.in_transaction:
                conn.rollback()

    return {
        "valid": True,
        "dry_run": True,
        "backup_id": meta["backup_id"],
        "source_student_id": meta["student_id"],
        "target_student_id": target_student_id or meta["student_id"],
        "records_to_import": counts["imported"],
        "records_to_skip": counts["skipped"],
        "conflicting_records": counts["conflicting"],
        "invalid_records": counts["rejected"],
        "estimated_import_bytes": est_bytes,
        "safe_to_restore": counts["rejected"] == 0,
        "details": {"conflicts": conflicts, "invalid": invalid_records},
    }


def import_student_portability_package(
    db_path, package, target_student_id=None, apply=False
):
    """Dry-run by default; when apply=True, atomically import and log record mappings."""
    if not apply:
        return preview_student_import(
            db_path, package, target_student_id=target_student_id
        )

    meta = validate_portability_package(package, target_student_id=target_student_id)
    imported_at = datetime.now(timezone.utc).isoformat()

    with db_transaction(db_path, immediate=True) as conn:
        counts, record_logs, conflicts, invalid_records = _plan_or_apply_import(
            conn, package, meta, apply=True
        )
        import_status = "partial" if (counts["rejected"] or counts["conflicting"]) else "applied"
        cur = conn.execute(
            """
            INSERT INTO student_data_imports (
                backup_id, student_id, package_checksum, imported_at,
                import_status, imported_count, skipped_count, rejected_count
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                meta["backup_id"],
                meta["student_id"],
                meta["checksum"],
                imported_at,
                import_status,
                counts["imported"],
                counts["skipped"],
                counts["rejected"],
            ),
        )
        import_id = cur.lastrowid

        if record_logs:
            conn.executemany(
                """
                INSERT INTO student_data_import_records (
                    import_id, source_table, source_record_id, target_record_id, import_action
                )
                VALUES (?, ?, ?, ?, ?);
                """,
                [(import_id, t, s, tgt, act) for t, s, tgt, act in record_logs],
            )

    return {
        "status": import_status,
        "dry_run": False,
        "import_id": import_id,
        "backup_id": meta["backup_id"],
        "student_id": meta["student_id"],
        "counts": counts,
        "details": {"conflicts": conflicts, "invalid": invalid_records},
    }
