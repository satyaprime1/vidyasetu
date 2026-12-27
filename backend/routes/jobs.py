"""Background Job Processing and Admin Monitoring API routes."""

import sqlite3
from flask import Blueprint, current_app, jsonify, request
from database import db_session
from services.authorization import require_admin_or_internal_service
from services.background_job_service import (
    BackgroundJobError,
    enqueue_job,
    execute_job,
    get_job,
    get_job_queue_diagnostics,
    list_jobs,
    recover_stalled_jobs,
    retry_job,
)
from services.database_health import check_database_health
from services.learner_evidence_quality_service import get_evidence_service_diagnostics
from services.sync_batch_service import get_sync_operational_diagnostics
from services.validation import error_response, parse_json_body, parse_positive_int

jobs_bp = Blueprint("jobs", __name__, url_prefix="/api/v1")


@jobs_bp.route("/jobs", methods=["POST"])
@require_admin_or_internal_service()
def enqueue_job_route():
    data, body_err = parse_json_body()
    if body_err:
        return body_err
    try:
        job, created = enqueue_job(
            current_app.config.get("DATABASE_PATH"),
            job_type=data.get("job_type"),
            student_id=data.get("student_id"),
            payload=data.get("payload"),
            idempotency_key=data.get("idempotency_key"),
            max_attempts=data.get("max_attempts", 3),
            scheduled_for=data.get("scheduled_for"),
        )
        return jsonify({"status": "success", "created": created, "job": job}), (201 if created else 200)
    except BackgroundJobError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while enqueueing job", 500)


@jobs_bp.route("/jobs", methods=["GET"])
@require_admin_or_internal_service()
def list_jobs_route():
    page = 1
    if request.args.get("page") is not None:
        page, err = parse_positive_int(request.args.get("page"), "page")
        if err:
            return error_response(err, 400)
    max_limit = int(current_app.config.get("MAX_PAGE_SIZE", 100))
    limit = int(current_app.config.get("DEFAULT_PAGE_SIZE", 20))
    if request.args.get("limit") is not None:
        limit, err = parse_positive_int(request.args.get("limit"), "limit")
        if err:
            return error_response(err, 400)
        if limit > max_limit:
            return error_response(f"'limit' cannot exceed {max_limit}", 400)
    try:
        res = list_jobs(
            current_app.config.get("DATABASE_PATH"),
            status=request.args.get("status"),
            job_type=request.args.get("job_type"),
            student_id=request.args.get("student_id"),
            page=page,
            limit=limit,
        )
        return jsonify({"status": "success", **res}), 200
    except BackgroundJobError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while listing jobs", 500)


@jobs_bp.route("/jobs/<int:job_id>", methods=["GET"])
@require_admin_or_internal_service()
def get_job_route(job_id):
    try:
        job = get_job(current_app.config.get("DATABASE_PATH"), job_id)
        return jsonify({"status": "success", "job": job}), 200
    except BackgroundJobError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while retrieving job", 500)


@jobs_bp.route("/jobs/<int:job_id>/execute", methods=["POST"])
@require_admin_or_internal_service()
def execute_job_route(job_id):
    try:
        job, already_completed = execute_job(current_app.config.get("DATABASE_PATH"), job_id)
        return jsonify(
            {"status": "success", "already_completed": already_completed, "job": job}
        ), 200
    except BackgroundJobError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while executing job", 500)


@jobs_bp.route("/jobs/<int:job_id>/retry", methods=["POST"])
@require_admin_or_internal_service()
def retry_job_route(job_id):
    try:
        job = retry_job(current_app.config.get("DATABASE_PATH"), job_id)
        return jsonify({"status": "success", "job": job}), 200
    except BackgroundJobError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while retrying job", 500)


@jobs_bp.route("/jobs/recover", methods=["POST"])
@require_admin_or_internal_service()
def recover_jobs_route():
    try:
        res = recover_stalled_jobs(current_app.config.get("DATABASE_PATH"))
        return jsonify({"status": "success", **res}), 200
    except sqlite3.Error:
        return error_response("Database error while recovering jobs", 500)


@jobs_bp.route("/admin/monitoring", methods=["GET"])
@require_admin_or_internal_service()
def admin_monitoring_route():
    db_path = current_app.config.get("DATABASE_PATH")
    try:
        with db_session(db_path) as conn:
            sync_diag = get_sync_operational_diagnostics(conn)
        return jsonify(
            {
                "status": "success",
                "database": check_database_health(db_path),
                "sync": sync_diag,
                "evidence": get_evidence_service_diagnostics(db_path),
                "jobs": get_job_queue_diagnostics(db_path),
            }
        ), 200
    except sqlite3.Error:
        return error_response("Database error while collecting monitoring diagnostics", 500)
