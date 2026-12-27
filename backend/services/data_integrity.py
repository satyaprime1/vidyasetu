"""Reusable SQLite learning data integrity audit engine."""

import json
import uuid
from datetime import datetime, timezone
from database import db_session, db_transaction
from services.event_lifecycle import VALID_LIFECYCLE_STATES
from services.validation import is_valid_iso_timestamp

REQUIRED_TABLES = (
    "lessons",
    "learning_progress",
    "quiz_attempts",
    "quiz_responses",
    "activity_events",
    "notes",
    "quizzes",
    "quiz_questions",
    "lesson_change_log",
    "backup_history",
    "integrity_audits",
    "recovery_audit_log",
)

REQUIRED_COLUMNS = {
    "lessons": {"id", "lesson_code", "subject", "grade", "title", "content_en"},
    "learning_progress": {"id", "student_id", "lesson_id", "status", "completion_percent", "sync_event_id"},
    "quiz_attempts": {"id", "student_id", "lesson_id", "score", "total_questions", "sync_event_id"},
    "quiz_responses": {"id", "attempt_id", "question_id", "selected_option", "is_correct"},
    "activity_events": {"id", "event_id", "student_id", "event_type", "entity_type", "entity_id", "client_timestamp", "lifecycle_state"},
    "notes": {"id", "student_id", "title", "body", "language", "sync_event_id"},
}


def _is_valid_sqlite_or_iso_ts(value):
    """Accept both ISO-8601 and SQLite CURRENT_TIMESTAMP ('YYYY-MM-DD HH:MM:SS') formats."""
    if not isinstance(value, str) or not value.strip():
        return False
    return is_valid_iso_timestamp(value)


def _add_issue(
    issues,
    category,
    severity,
    table,
    record_id,
    description,
    recommended_action,
    auto_repair_safe=False,
    repair_action=None,
):
    issues.append(
        {
            "category": category,
            "severity": severity,
            "table": table,
            "record_id": str(record_id),
            "description": description,
            "recommended_action": recommended_action,
            "auto_repair_safe": auto_repair_safe,
            "repair_action": repair_action,
        }
    )


def run_integrity_audit(db_path, persist=True):
    """Run all A-E integrity checks on SQLite and return a structured audit report."""
    audit_id = f"aud_{uuid.uuid4().hex}"
    executed_at = datetime.now(timezone.utc).isoformat()
    issues = []
    total_records_checked = 0

    with db_session(db_path) as conn:
        conn.execute("BEGIN;")
        try:
            # A. DATABASE INTEGRITY
            ic_rows = conn.execute("PRAGMA integrity_check(1);").fetchall()
            if not ic_rows or str(ic_rows[0][0]).lower() != "ok":
                _add_issue(
                    issues,
                    "database_integrity",
                    "critical",
                    "sqlite_master",
                    "integrity_check",
                    "SQLite PRAGMA integrity_check failed",
                    "Restore from a verified backup",
                    auto_repair_safe=False,
                )

            fk_rows = conn.execute("PRAGMA foreign_key_check;").fetchall()
            for fk in fk_rows:
                _add_issue(
                    issues,
                    "database_integrity",
                    "critical",
                    fk["table"],
                    fk["rowid"],
                    f"Foreign key violation referencing '{fk['parent']}'",
                    "Inspect orphaned record and restore or clean up manually",
                    auto_repair_safe=False,
                )

            existing_tables = {
                r["name"]
                for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';"
                ).fetchall()
            }
            for tbl in REQUIRED_TABLES:
                if tbl not in existing_tables:
                    _add_issue(
                        issues,
                        "database_integrity",
                        "critical",
                        tbl,
                        "table_missing",
                        f"Required table '{tbl}' is missing",
                        "Run database initialization/migration",
                        auto_repair_safe=False,
                    )

            for tbl, req_cols in REQUIRED_COLUMNS.items():
                if tbl in existing_tables:
                    actual_cols = {
                        r["name"] for r in conn.execute(f"PRAGMA table_info({tbl});").fetchall()
                    }
                    missing_cols = sorted(req_cols - actual_cols)
                    if missing_cols:
                        _add_issue(
                            issues,
                            "database_integrity",
                            "critical",
                            tbl,
                            "columns_missing",
                            f"Missing required column(s): {', '.join(missing_cols)}",
                            "Run additive database migration",
                            auto_repair_safe=False,
                        )

            # Count records across core learner tables
            for tbl in ("learning_progress", "quiz_attempts", "quiz_responses", "activity_events", "notes"):
                if tbl in existing_tables:
                    total_records_checked += conn.execute(f"SELECT COUNT(*) FROM {tbl};").fetchone()[0]

            # B. STUDENT DATA INTEGRITY
            for r in conn.execute(
                "SELECT lp.id, lp.lesson_id FROM learning_progress lp "
                "LEFT JOIN lessons l ON l.id = lp.lesson_id WHERE l.id IS NULL;"
            ).fetchall():
                _add_issue(
                    issues,
                    "student_data_integrity",
                    "critical",
                    "learning_progress",
                    r["id"],
                    f"Progress record references missing lesson_id {r['lesson_id']}",
                    "Manual review required; do not delete learner progress automatically",
                )

            for r in conn.execute(
                "SELECT id FROM learning_progress WHERE TRIM(COALESCE(student_id, '')) = '' OR TRIM(COALESCE(sync_event_id, '')) = '';"
            ).fetchall():
                _add_issue(
                    issues,
                    "student_data_integrity",
                    "critical",
                    "learning_progress",
                    r["id"],
                    "Missing mandatory student_id or sync_event_id",
                    "Manual review required",
                )

            for r in conn.execute(
                "SELECT qa.id, qa.lesson_id, qa.quiz_id FROM quiz_attempts qa "
                "LEFT JOIN lessons l ON l.id = qa.lesson_id "
                "LEFT JOIN quizzes q ON q.id = qa.quiz_id "
                "WHERE l.id IS NULL OR (qa.quiz_id IS NOT NULL AND q.id IS NULL);"
            ).fetchall():
                _add_issue(
                    issues,
                    "student_data_integrity",
                    "critical",
                    "quiz_attempts",
                    r["id"],
                    "Quiz attempt references missing lesson or quiz",
                    "Manual review required",
                )

            for r in conn.execute(
                "SELECT qr.id FROM quiz_responses qr "
                "LEFT JOIN quiz_attempts qa ON qa.id = qr.attempt_id "
                "LEFT JOIN quiz_questions qq ON qq.id = qr.question_id "
                "WHERE qa.id IS NULL OR qq.id IS NULL;"
            ).fetchall():
                _add_issue(
                    issues,
                    "student_data_integrity",
                    "critical",
                    "quiz_responses",
                    r["id"],
                    "Quiz response references missing attempt or question",
                    "Manual review required",
                )

            # C. QUIZ CONSISTENCY
            for r in conn.execute(
                """
                SELECT qa.id, qa.score, qa.total_questions,
                       COUNT(qr.id) AS resp_count,
                       COALESCE(SUM(qr.is_correct), 0) AS verified_score
                FROM quiz_attempts qa
                LEFT JOIN quiz_responses qr ON qr.attempt_id = qa.id
                GROUP BY qa.id, qa.score, qa.total_questions
                HAVING COUNT(qr.id) > 0;
                """
            ).fetchall():
                if r["resp_count"] < r["total_questions"]:
                    _add_issue(
                        issues,
                        "quiz_consistency",
                        "warning",
                        "quiz_attempts",
                        r["id"],
                        f"Incomplete quiz responses ({r['resp_count']}/{r['total_questions']})",
                        "Manual review required; incomplete responses cannot be safely re-graded",
                        auto_repair_safe=False,
                    )
                elif r["resp_count"] == r["total_questions"] and r["verified_score"] != r["score"]:
                    _add_issue(
                        issues,
                        "quiz_consistency",
                        "critical",
                        "quiz_attempts",
                        r["id"],
                        f"Stored score ({r['score']}) differs from verified response sum ({r['verified_score']})",
                        "Recalculate score from verified quiz_responses",
                        auto_repair_safe=True,
                        repair_action="recalculate_quiz_score",
                    )

            for r in conn.execute(
                "SELECT attempt_id, question_id, COUNT(*) AS cnt FROM quiz_responses "
                "GROUP BY attempt_id, question_id HAVING COUNT(*) > 1;"
            ).fetchall():
                _add_issue(
                    issues,
                    "quiz_consistency",
                    "critical",
                    "quiz_responses",
                    f"{r['attempt_id']}:{r['question_id']}",
                    f"Duplicate quiz responses ({r['cnt']} rows)",
                    "Manual review required",
                )

            # D. SYNCHRONIZATION CONSISTENCY
            for r in conn.execute(
                "SELECT id, event_id, lifecycle_state, sync_status, payload_hash, processed_at "
                "FROM activity_events;"
            ).fetchall():
                lstate = r["lifecycle_state"]
                if lstate == "processing":
                    _add_issue(
                        issues,
                        "synchronization_consistency",
                        "warning",
                        "activity_events",
                        r["id"],
                        f"Event '{r['event_id']}' stuck in 'processing' state",
                        "Transition stuck event to 'retryable' or 'rejected' based on attempt count",
                        auto_repair_safe=True,
                        repair_action="recover_stuck_processing",
                    )
                elif lstate not in VALID_LIFECYCLE_STATES:
                    _add_issue(
                        issues,
                        "synchronization_consistency",
                        "critical",
                        "activity_events",
                        r["id"],
                        f"Invalid lifecycle_state '{lstate}'",
                        "Manual review required",
                    )

                if lstate in ("processed", "duplicate", "conflict") and not r["payload_hash"]:
                    _add_issue(
                        issues,
                        "synchronization_consistency",
                        "warning",
                        "activity_events",
                        r["id"],
                        f"Event '{r['event_id']}' missing payload_hash",
                        "Backfill deterministic SHA-256 payload_hash",
                        auto_repair_safe=True,
                        repair_action="backfill_payload_hash",
                    )

                if lstate == "processed" and not r["processed_at"]:
                    _add_issue(
                        issues,
                        "synchronization_consistency",
                        "warning",
                        "activity_events",
                        r["id"],
                        f"Processed event '{r['event_id']}' missing processed_at timestamp",
                        "Backfill processed_at from existing attempt/updated timestamp",
                        auto_repair_safe=True,
                        repair_action="backfill_processed_at",
                    )

            # E. TIMESTAMP CONSISTENCY
            for r in conn.execute(
                "SELECT id, last_accessed_at FROM learning_progress WHERE last_accessed_at IS NOT NULL;"
            ).fetchall():
                if not _is_valid_sqlite_or_iso_ts(r["last_accessed_at"]):
                    _add_issue(
                        issues,
                        "timestamp_consistency",
                        "warning",
                        "learning_progress",
                        r["id"],
                        f"Invalid last_accessed_at timestamp: '{r['last_accessed_at']}'",
                        "Manual review required",
                    )

            for r in conn.execute(
                "SELECT id, client_timestamp FROM activity_events;"
            ).fetchall():
                if not _is_valid_sqlite_or_iso_ts(r["client_timestamp"]):
                    _add_issue(
                        issues,
                        "timestamp_consistency",
                        "warning",
                        "activity_events",
                        r["id"],
                        f"Invalid or missing client_timestamp: '{r['client_timestamp']}'",
                        "Manual review required",
                    )

            for r in conn.execute(
                "SELECT id, attempted_at FROM quiz_attempts;"
            ).fetchall():
                if not _is_valid_sqlite_or_iso_ts(r["attempted_at"]):
                    _add_issue(
                        issues,
                        "timestamp_consistency",
                        "warning",
                        "quiz_attempts",
                        r["id"],
                        f"Invalid or missing attempted_at: '{r['attempted_at']}'",
                        "Manual review required",
                    )
        finally:
            if conn.in_transaction:
                conn.rollback()

    issues_by_category = {}
    has_critical = False
    for iss in issues:
        cat = iss["category"]
        issues_by_category[cat] = issues_by_category.get(cat, 0) + 1
        if iss["severity"] == "critical":
            has_critical = True

    overall_status = (
        "critical" if has_critical else ("warning" if issues else "healthy")
    )

    report = {
        "audit_id": audit_id,
        "executed_at": executed_at,
        "overall_status": overall_status,
        "total_records_checked": total_records_checked,
        "issues_detected": len(issues),
        "issues_by_category": issues_by_category,
        "issues": issues,
    }

    if persist:
        with db_transaction(db_path, immediate=True) as conn:
            conn.execute(
                """
                INSERT INTO integrity_audits (
                    audit_id, executed_at, overall_status,
                    total_records_checked, issues_detected, report_json
                )
                VALUES (?, ?, ?, ?, ?, ?);
                """,
                (
                    audit_id,
                    executed_at,
                    overall_status,
                    total_records_checked,
                    len(issues),
                    json.dumps(report),
                ),
            )

    return report
