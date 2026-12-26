"""Safe, deterministic learning data recovery engine with dry-run & audit trail."""

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from config import Config
from database import db_session, db_transaction
from services.data_integrity import run_integrity_audit
from services.event_lifecycle import compute_event_payload_hash


def create_verified_snapshot(db_path, snapshot_path):
    """Create a consistent SQLite hot-backup snapshot before applying repairs."""
    src = sqlite3.connect(db_path)
    dst = sqlite3.connect(snapshot_path)
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()


def _load_audit_report(db_path, audit_id):
    with db_session(db_path) as conn:
        row = conn.execute(
            "SELECT report_json FROM integrity_audits WHERE audit_id = ?;",
            (audit_id,),
        ).fetchone()
        if row is None:
            raise ValueError(f"Audit report '{audit_id}' not found")
        return json.loads(row["report_json"])


def execute_safe_recovery(
    db_path, audit_report=None, audit_id=None, apply=False, snapshot_path=None
):
    """Preview (dry-run) or atomically apply deterministic, proven-safe repairs."""
    if audit_report is None:
        if audit_id is not None:
            audit_report = _load_audit_report(db_path, audit_id)
        else:
            audit_report = run_integrity_audit(db_path, persist=True)

    target_audit_id = audit_report["audit_id"]
    recovery_id = f"rec_{uuid.uuid4().hex}"
    executed_at = datetime.now(timezone.utc).isoformat()
    max_retries = max(1, int(getattr(Config, "MAX_SYNC_EVENT_RETRIES", 3)))

    applied_repairs = []
    rejected_repairs = []

    if apply and snapshot_path:
        create_verified_snapshot(db_path, snapshot_path)

    with db_transaction(db_path, immediate=True) as conn:
        for issue in audit_report.get("issues", []):
            tbl = issue["table"]
            rec_id = issue["record_id"]
            action = issue.get("repair_action")

            if not issue.get("auto_repair_safe") or not action:
                entry = {
                    "table": tbl,
                    "record_id": rec_id,
                    "action": "manual_review_required",
                    "reason": issue["description"],
                    "status": "rejected",
                }
                rejected_repairs.append(entry)
                if apply:
                    conn.execute(
                        """
                        INSERT INTO recovery_audit_log (
                            recovery_id, audit_id, affected_table, affected_record_id,
                            action_performed, previous_value_json, new_value_json,
                            executed_at, recovery_status
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'rejected');
                        """,
                        (
                            recovery_id,
                            target_audit_id,
                            tbl,
                            rec_id,
                            "manual_review_required",
                            json.dumps({"description": issue["description"]}),
                            None,
                            executed_at,
                        ),
                    )
                continue

            prev_snapshot = None
            new_snapshot = None

            if action == "recalculate_quiz_score":
                row = conn.execute(
                    """
                    SELECT qa.id, qa.score, qa.total_questions,
                           COUNT(qr.id) AS resp_count,
                           COALESCE(SUM(qr.is_correct), 0) AS verified_score
                    FROM quiz_attempts qa
                    LEFT JOIN quiz_responses qr ON qr.attempt_id = qa.id
                    WHERE qa.id = ?
                    GROUP BY qa.id, qa.score, qa.total_questions;
                    """,
                    (int(rec_id),),
                ).fetchone()
                if row is None or row["resp_count"] != row["total_questions"]:
                    rejected_repairs.append(
                        {"table": tbl, "record_id": rec_id, "action": action, "reason": "Responses no longer unambiguous", "status": "rejected"}
                    )
                    continue
                prev_snapshot = {"score": row["score"]}
                new_snapshot = {"score": int(row["verified_score"])}
                if apply:
                    conn.execute(
                        "UPDATE quiz_attempts SET score = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?;",
                        (int(row["verified_score"]), int(rec_id)),
                    )

            elif action == "recover_stuck_processing":
                row = conn.execute(
                    "SELECT id, lifecycle_state, processing_attempts, last_error_code "
                    "FROM activity_events WHERE id = ?;",
                    (int(rec_id),),
                ).fetchone()
                if row is None or row["lifecycle_state"] != "processing":
                    continue
                next_state = (
                    "retryable" if row["processing_attempts"] < max_retries else "rejected"
                )
                err_code = (
                    "INTERRUPTED_REQUEST" if next_state == "retryable" else "MAX_RETRIES_EXCEEDED"
                )
                prev_snapshot = {
                    "lifecycle_state": row["lifecycle_state"],
                    "last_error_code": row["last_error_code"],
                }
                new_snapshot = {
                    "lifecycle_state": next_state,
                    "last_error_code": err_code,
                }
                if apply:
                    conn.execute(
                        "UPDATE activity_events SET lifecycle_state = ?, last_error_code = ?, "
                        "updated_at = CURRENT_TIMESTAMP WHERE id = ?;",
                        (next_state, err_code, int(rec_id)),
                    )

            elif action == "backfill_payload_hash":
                row = conn.execute(
                    "SELECT id, entity_type, entity_id, payload_json, payload_hash "
                    "FROM activity_events WHERE id = ?;",
                    (int(rec_id),),
                ).fetchone()
                if row is None or row["payload_hash"]:
                    continue
                computed = compute_event_payload_hash(
                    row["entity_type"],
                    row["entity_id"],
                    json.loads(row["payload_json"] or "{}"),
                )
                prev_snapshot = {"payload_hash": None}
                new_snapshot = {"payload_hash": computed}
                if apply:
                    conn.execute(
                        "UPDATE activity_events SET payload_hash = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?;",
                        (computed, int(rec_id)),
                    )

            elif action == "backfill_processed_at":
                row = conn.execute(
                    "SELECT id, processed_at, last_attempt_at, updated_at, created_at "
                    "FROM activity_events WHERE id = ?;",
                    (int(rec_id),),
                ).fetchone()
                if row is None or row["processed_at"]:
                    continue
                ts = row["last_attempt_at"] or row["updated_at"] or row["created_at"] or executed_at
                prev_snapshot = {"processed_at": None}
                new_snapshot = {"processed_at": ts}
                if apply:
                    conn.execute(
                        "UPDATE activity_events SET processed_at = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?;",
                        (ts, int(rec_id)),
                    )

            repair_record = {
                "table": tbl,
                "record_id": rec_id,
                "action": action,
                "previous_value": prev_snapshot,
                "new_value": new_snapshot,
                "status": "applied" if apply else "dry_run",
            }
            applied_repairs.append(repair_record)

            if apply:
                conn.execute(
                    """
                    INSERT INTO recovery_audit_log (
                        recovery_id, audit_id, affected_table, affected_record_id,
                        action_performed, previous_value_json, new_value_json,
                        executed_at, recovery_status
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'applied');
                    """,
                    (
                        recovery_id,
                        target_audit_id,
                        tbl,
                        rec_id,
                        action,
                        json.dumps(prev_snapshot),
                        json.dumps(new_snapshot),
                        executed_at,
                    ),
                )

        if not apply:
            conn.rollback()

    return {
        "recovery_id": recovery_id,
        "audit_id": target_audit_id,
        "mode": "apply" if apply else "dry_run",
        "dry_run": not apply,
        "executed_at": executed_at,
        "repairs_count": len(applied_repairs),
        "rejected_count": len(rejected_repairs),
        "repairs": applied_repairs,
        "rejected": rejected_repairs,
    }
