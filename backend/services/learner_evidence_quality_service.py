"""Round 7 Learner Evidence Quality Validation and Diagnostics Service."""

from datetime import datetime
from database import db_session
from services.learner_evidence_service import (
    _collect_evidence_items,
    validate_evidence_filters,
)

EVIDENCE_SOURCE_TABLES = (
    "lessons",
    "learning_progress",
    "quiz_attempts",
    "quiz_responses",
    "activity_events",
    "study_sessions",
    "learning_goal_milestones",
    "notes",
)

EXPECTED_EVIDENCE_INDEXES = (
    "idx_learning_progress_student_status",
    "idx_quiz_attempts_student_attempted",
    "idx_activity_events_student_ts",
    "idx_study_sessions_student_date",
    "idx_notes_student_updated",
)


def _is_valid_iso_timestamp(value):
    if not isinstance(value, str) or not value.strip():
        return False
    raw = value.strip()
    if len(raw) == 10:
        try:
            datetime.strptime(raw, "%Y-%m-%d")
            return True
        except ValueError:
            return False
    if " " in raw and "T" not in raw:
        raw = raw.replace(" ", "T")
    try:
        datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return True
    except ValueError:
        return False


def assess_student_evidence_quality(
    db_path,
    student_id,
    *,
    start_date=None,
    end_date=None,
    issue_limit=100,
):
    """Validate learner evidence quality, provenance, and sync readiness without altering data."""
    filters = validate_evidence_filters(start_date=start_date, end_date=end_date, sort_order="desc")
    with db_session(db_path) as conn:
        items = _collect_evidence_items(
            conn,
            student_id,
            filters,
            include_recommendations=False,
        )

    issues = []
    issues_by_type = {}
    records_with_issues = set()
    seen_sync_refs = {}
    pending_sync_count = 0
    conflict_sync_count = 0

    def _record_issue(item, issue_type, severity, message):
        records_with_issues.add(item["evidence_id"])
        issues_by_type[issue_type] = issues_by_type.get(issue_type, 0) + 1
        if len(issues) < issue_limit:
            issues.append(
                {
                    "evidence_id": item["evidence_id"],
                    "evidence_type": item["evidence_type"],
                    "source_table": item["source_table"],
                    "source_id": item["source_id"],
                    "issue_type": issue_type,
                    "severity": severity,
                    "message": message,
                }
            )

    for item in items:
        if not _is_valid_iso_timestamp(item.get("occurred_at")):
            _record_issue(
                item,
                "invalid_timestamp",
                "high",
                f"Evidence '{item['evidence_id']}' has missing or invalid timestamp.",
            )

        score = item.get("score_percent")
        if score is not None and (score < 0.0 or score > 100.0):
            _record_issue(
                item,
                "out_of_range_score",
                "high",
                f"Score percent {score} is outside [0, 100].",
            )

        duration = item.get("duration_minutes")
        if duration is not None and duration < 0:
            _record_issue(
                item,
                "negative_duration",
                "medium",
                f"Duration minutes {duration} cannot be negative.",
            )

        if item["evidence_type"] in ("lesson_progress", "quiz_attempt") and item.get("lesson_id") is None:
            _record_issue(
                item,
                "missing_lesson_reference",
                "high",
                f"Evidence '{item['evidence_id']}' is missing a valid lesson_id.",
            )

        if not item.get("summary") or not item.get("status"):
            _record_issue(
                item,
                "incomplete_metadata",
                "low",
                f"Evidence '{item['evidence_id']}' is missing summary or status.",
            )

        sync_id = item.get("sync_event_id")
        if sync_id:
            key = (item["source_table"], sync_id)
            if key in seen_sync_refs:
                _record_issue(
                    item,
                    "duplicate_sync_reference",
                    "high",
                    f"Duplicate sync_event_id '{sync_id}' in {item['source_table']}.",
                )
            else:
                seen_sync_refs[key] = item["evidence_id"]

        if item["evidence_type"] == "activity_event":
            sync_status = item.get("status")
            if sync_status == "pending":
                pending_sync_count += 1
            elif sync_status == "conflict":
                conflict_sync_count += 1
                _record_issue(
                    item,
                    "sync_conflict_unresolved",
                    "medium",
                    f"Activity event '{sync_id}' has unresolved sync conflict.",
                )

    total = len(items)
    valid_count = max(0, total - len(records_with_issues))
    quality_score = round((valid_count / float(total)) * 100.0, 2) if total > 0 else None

    return {
        "student_id": student_id,
        "filters": filters,
        "total_records_inspected": total,
        "valid_records_count": valid_count,
        "records_with_issues_count": len(records_with_issues),
        "issue_count": sum(issues_by_type.values()),
        "quality_score_percent": quality_score,
        "sync_readiness": {
            "pending_events_count": pending_sync_count,
            "conflict_events_count": conflict_sync_count,
        },
        "issues_by_type": issues_by_type,
        "issues": issues,
    }


def get_evidence_service_diagnostics(db_path):
    """Inspect SQLite evidence tables, row counts, and expected indexes."""
    with db_session(db_path) as conn:
        existing_tables = {
            row["name"]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table';"
            ).fetchall()
        }
        existing_indexes = {
            row["name"]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='index';"
            ).fetchall()
        }

        table_counts = {}
        missing_tables = []
        for table in EVIDENCE_SOURCE_TABLES:
            if table in existing_tables:
                cnt = conn.execute(f"SELECT COUNT(*) AS cnt FROM {table};").fetchone()["cnt"]
                table_counts[table] = int(cnt)
            else:
                missing_tables.append(table)

    missing_indexes = [idx for idx in EXPECTED_EVIDENCE_INDEXES if idx not in existing_indexes]
    healthy = len(missing_tables) == 0 and len(missing_indexes) == 0

    return {
        "status": "healthy" if healthy else "degraded",
        "table_counts": table_counts,
        "missing_tables": missing_tables,
        "expected_indexes_present": len(EXPECTED_EVIDENCE_INDEXES) - len(missing_indexes),
        "expected_indexes_total": len(EXPECTED_EVIDENCE_INDEXES),
        "missing_indexes": missing_indexes,
    }
