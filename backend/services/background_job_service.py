"""Persistent Background Job and Task Processing Engine for VidyaSetu."""

from datetime import datetime, timezone
import json
from database import db_session, db_transaction
from services.learner_evidence_quality_service import assess_student_evidence_quality
from services.notification_service import sync_student_notifications_from_events
from services.study_plan_analytics_service import get_study_plan_analytics

VALID_JOB_TYPES = frozenset({"notification_sync", "evidence_quality_scan", "study_plan_analytics"})
VALID_JOB_STATUSES = frozenset({"queued", "running", "completed", "failed", "cancelled"})


class BackgroundJobError(Exception):
    """Domain validation, state-transition, or execution error for background jobs."""

    def __init__(self, message, status_code=400, code="background_job_error"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


def _utc_now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _serialize_job(row):
    return {
        "id": row["id"],
        "job_type": row["job_type"],
        "student_id": row["student_id"],
        "idempotency_key": row["idempotency_key"],
        "payload": json.loads(row["payload_json"]) if row["payload_json"] else None,
        "status": row["status"],
        "attempts": row["attempts"],
        "max_attempts": row["max_attempts"],
        "last_error": row["last_error"],
        "result": json.loads(row["result_json"]) if row["result_json"] else None,
        "scheduled_for": row["scheduled_for"],
        "started_at": row["started_at"],
        "completed_at": row["completed_at"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def enqueue_job(
    db_path,
    *,
    job_type,
    student_id=None,
    payload=None,
    idempotency_key=None,
    max_attempts=3,
    scheduled_for=None,
):
    """Create a persistent background job idempotently."""
    if not isinstance(job_type, str) or job_type.strip() not in VALID_JOB_TYPES:
        raise BackgroundJobError(
            f"'job_type' must be one of: {', '.join(sorted(VALID_JOB_TYPES))}",
            400,
            "invalid_job_type",
        )
    cleaned_type = job_type.strip()
    if isinstance(max_attempts, bool) or not isinstance(max_attempts, int) or max_attempts < 1 or max_attempts > 10:
        raise BackgroundJobError("'max_attempts' must be between 1 and 10", 400, "invalid_max_attempts")
    if payload is not None and not isinstance(payload, dict):
        raise BackgroundJobError("'payload' must be an object", 400, "invalid_payload")

    cleaned_student = student_id.strip() if isinstance(student_id, str) and student_id.strip() else None
    if not cleaned_student:
        raise BackgroundJobError("'student_id' must be a non-empty string", 400, "invalid_student_id")

    cleaned_idem = (
        idempotency_key.strip()
        if isinstance(idempotency_key, str) and idempotency_key.strip()
        else None
    )
    now_iso = _utc_now_iso()

    with db_transaction(db_path, immediate=True) as conn:
        if cleaned_idem:
            existing = conn.execute(
                "SELECT * FROM background_jobs WHERE idempotency_key = ?;",
                (cleaned_idem,),
            ).fetchone()
            if existing:
                return _serialize_job(existing), False

        cur = conn.execute(
            """
            INSERT INTO background_jobs (
                job_type, student_id, idempotency_key, payload_json,
                status, attempts, max_attempts, scheduled_for, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, 'queued', 0, ?, ?, ?, ?);
            """,
            (
                cleaned_type,
                cleaned_student,
                cleaned_idem,
                json.dumps(payload) if payload is not None else None,
                max_attempts,
                scheduled_for,
                now_iso,
                now_iso,
            ),
        )
        row = conn.execute("SELECT * FROM background_jobs WHERE id = ?;", (cur.lastrowid,)).fetchone()
        return _serialize_job(row), True


def get_job(db_path, job_id):
    """Retrieve a background job by ID."""
    with db_session(db_path) as conn:
        row = conn.execute("SELECT * FROM background_jobs WHERE id = ?;", (job_id,)).fetchone()
        if not row:
            raise BackgroundJobError("Background job not found", 404, "job_not_found")
        return _serialize_job(row)


def list_jobs(db_path, *, status=None, job_type=None, student_id=None, page=1, limit=20):
    """List and filter background jobs with pagination."""
    clauses = []
    params = []
    if status:
        st = status.strip().lower()
        if st not in VALID_JOB_STATUSES:
            raise BackgroundJobError("Invalid job 'status'", 400, "invalid_status")
        clauses.append("status = ?")
        params.append(st)
    if job_type:
        jt = job_type.strip()
        if jt not in VALID_JOB_TYPES:
            raise BackgroundJobError("Invalid 'job_type'", 400, "invalid_job_type")
        clauses.append("job_type = ?")
        params.append(jt)
    if student_id:
        clauses.append("student_id = ?")
        params.append(student_id.strip())

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    offset = (page - 1) * limit
    with db_session(db_path) as conn:
        total = conn.execute(f"SELECT COUNT(*) AS cnt FROM background_jobs {where_sql};", params).fetchone()["cnt"]
        rows = conn.execute(
            f"""
            SELECT * FROM background_jobs {where_sql}
            ORDER BY id DESC LIMIT ? OFFSET ?;
            """,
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
        "jobs": [_serialize_job(r) for r in rows],
    }


def _run_job_handler(db_path, job_row):
    payload = json.loads(job_row["payload_json"]) if job_row["payload_json"] else {}
    if payload.get("simulate_failure"):
        raise RuntimeError(str(payload.get("failure_reason") or "Simulated job failure"))

    jt = job_row["job_type"]
    sid = job_row["student_id"]
    if jt == "notification_sync":
        return sync_student_notifications_from_events(
            db_path, sid, reference_date=payload.get("reference_date")
        )
    if jt == "evidence_quality_scan":
        return assess_student_evidence_quality(
            db_path,
            sid,
            start_date=payload.get("start_date"),
            end_date=payload.get("end_date"),
        )
    if jt == "study_plan_analytics":
        return get_study_plan_analytics(
            db_path,
            sid,
            start_date=payload.get("start_date"),
            end_date=payload.get("end_date"),
            reference_date=payload.get("reference_date"),
        )
    raise BackgroundJobError(f"Unsupported job_type '{jt}'", 400, "invalid_job_type")


def execute_job(db_path, job_id):
    """Execute a queued job safely with duplicate-execution protection."""
    now_iso = _utc_now_iso()
    with db_transaction(db_path, immediate=True) as conn:
        row = conn.execute("SELECT * FROM background_jobs WHERE id = ?;", (job_id,)).fetchone()
        if not row:
            raise BackgroundJobError("Background job not found", 404, "job_not_found")
        if row["status"] == "completed":
            return _serialize_job(row), True
        if row["status"] == "running":
            raise BackgroundJobError("Job is already running", 409, "job_already_running")
        if row["status"] == "cancelled":
            raise BackgroundJobError("Cannot execute a cancelled job", 409, "job_cancelled")
        if row["status"] == "failed":
            raise BackgroundJobError(
                "Job is in 'failed' state; call retry before executing again",
                409,
                "retry_required",
            )

        conn.execute(
            """
            UPDATE background_jobs
            SET status = 'running', attempts = attempts + 1, started_at = ?, updated_at = ?
            WHERE id = ?;
            """,
            (now_iso, now_iso, job_id),
        )
        claimed = conn.execute("SELECT * FROM background_jobs WHERE id = ?;", (job_id,)).fetchone()

    try:
        result = _run_job_handler(db_path, claimed)
        done_iso = _utc_now_iso()
        with db_transaction(db_path, immediate=True) as conn:
            conn.execute(
                """
                UPDATE background_jobs
                SET status = 'completed', result_json = ?, last_error = NULL,
                    completed_at = ?, updated_at = ?
                WHERE id = ?;
                """,
                (json.dumps(result), done_iso, done_iso, job_id),
            )
            final_row = conn.execute("SELECT * FROM background_jobs WHERE id = ?;", (job_id,)).fetchone()
        return _serialize_job(final_row), False
    except Exception as exc:
        fail_iso = _utc_now_iso()
        with db_transaction(db_path, immediate=True) as conn:
            conn.execute(
                """
                UPDATE background_jobs
                SET status = 'failed', last_error = ?, updated_at = ?
                WHERE id = ?;
                """,
                (str(exc)[:500], fail_iso, job_id),
            )
            failed_row = conn.execute("SELECT * FROM background_jobs WHERE id = ?;", (job_id,)).fetchone()
        return _serialize_job(failed_row), False


def retry_job(db_path, job_id):
    """Re-queue a failed job if attempts < max_attempts."""
    now_iso = _utc_now_iso()
    with db_transaction(db_path, immediate=True) as conn:
        row = conn.execute("SELECT * FROM background_jobs WHERE id = ?;", (job_id,)).fetchone()
        if not row:
            raise BackgroundJobError("Background job not found", 404, "job_not_found")
        if row["status"] != "failed":
            raise BackgroundJobError("Only 'failed' jobs can be retried", 409, "invalid_transition")
        if row["attempts"] >= row["max_attempts"]:
            raise BackgroundJobError(
                f"Maximum retry attempts ({row['max_attempts']}) exhausted",
                409,
                "max_attempts_exhausted",
            )
        conn.execute(
            "UPDATE background_jobs SET status = 'queued', updated_at = ? WHERE id = ?;",
            (now_iso, job_id),
        )
        updated = conn.execute("SELECT * FROM background_jobs WHERE id = ?;", (job_id,)).fetchone()
        return _serialize_job(updated)


def recover_stalled_jobs(db_path):
    """Recover interrupted 'running' jobs back to 'queued' or 'failed' if exhausted."""
    now_iso = _utc_now_iso()
    recovered_queued = 0
    marked_failed = 0
    with db_transaction(db_path, immediate=True) as conn:
        running = conn.execute(
            "SELECT id, attempts, max_attempts FROM background_jobs WHERE status = 'running';"
        ).fetchall()
        for row in running:
            if row["attempts"] < row["max_attempts"]:
                conn.execute(
                    """
                    UPDATE background_jobs
                    SET status = 'queued', last_error = 'Recovered from interrupted running state', updated_at = ?
                    WHERE id = ?;
                    """,
                    (now_iso, row["id"]),
                )
                recovered_queued += 1
            else:
                conn.execute(
                    """
                    UPDATE background_jobs
                    SET status = 'failed', last_error = 'Interrupted at max_attempts', updated_at = ?
                    WHERE id = ?;
                    """,
                    (now_iso, row["id"]),
                )
                marked_failed += 1
    return {
        "recovered_to_queued": recovered_queued,
        "marked_failed": marked_failed,
    }


def get_job_queue_diagnostics(db_path):
    """Return aggregate background job counts by status for admin monitoring."""
    with db_session(db_path) as conn:
        rows = conn.execute(
            "SELECT status, COUNT(*) AS cnt FROM background_jobs GROUP BY status;"
        ).fetchall()
    counts = {st: 0 for st in VALID_JOB_STATUSES}
    for row in rows:
        counts[row["status"]] = int(row["cnt"])
    return {
        "total_jobs": sum(counts.values()),
        "counts_by_status": counts,
    }
