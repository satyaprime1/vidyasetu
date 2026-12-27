"""Round 7 Revision Scheduling, Study Plan Generation & Planning Analytics Routes."""

import sqlite3
from flask import Blueprint, current_app, g, jsonify, request
from services.authorization import require_auth, resolve_authorized_student_id
from services.revision_scheduler_service import (
    RevisionSchedulerError,
    complete_revision,
    get_revision_history_and_frequency,
    get_revision_schedule,
    reschedule_revision,
    schedule_revision,
    update_revision_status,
)
from services.study_plan_analytics_service import get_study_plan_analytics
from services.study_plan_generator import generate_study_plan_proposal
from services.study_planner import StudyPlannerError
from services.validation import error_response, parse_json_body, parse_positive_int

revision_planning_bp = Blueprint("revision_planning", __name__, url_prefix="/api/v1/students")


def _is_admin():
    account = getattr(g, "auth_account", None)
    return bool(account and account.get("role") == "admin")


@revision_planning_bp.route("/<student_id>/revision-schedule", methods=["GET"])
@require_auth()
def get_revision_schedule_route(student_id):
    """Retrieve upcoming, overdue, or historical revision tasks for a student."""
    resolved_id, auth_err = resolve_authorized_student_id(student_id.strip())
    if auth_err:
        return auth_err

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
            return error_response(f"'limit' cannot exceed maximum page size of {max_limit}", 400)

    bucket = (request.args.get("bucket") or "all").strip().lower()
    ref_date = request.args.get("reference_date")
    include_history = (request.args.get("include_frequency") or "false").strip().lower() in ("true", "1")

    try:
        payload = get_revision_schedule(
            current_app.config.get("DATABASE_PATH"),
            resolved_id,
            bucket=bucket,
            reference_date=ref_date,
            page=page,
            limit=limit,
        )
        if include_history:
            freq_data = get_revision_history_and_frequency(
                current_app.config.get("DATABASE_PATH"),
                resolved_id,
                subject=request.args.get("subject"),
            )
            payload["topic_frequency"] = freq_data["topic_frequency"]
        return jsonify({"status": "success", **payload}), 200
    except RevisionSchedulerError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while retrieving revision schedule", 500)


@revision_planning_bp.route("/<student_id>/revision-sessions", methods=["POST"])
@require_auth()
def schedule_revision_route(student_id):
    """Schedule a new revision task with idempotency and duplicate-active protection."""
    resolved_id, auth_err = resolve_authorized_student_id(student_id.strip())
    if auth_err:
        return auth_err

    data, body_err = parse_json_body()
    if body_err:
        return body_err

    try:
        revision, created = schedule_revision(
            current_app.config.get("DATABASE_PATH"),
            resolved_id,
            topic=data.get("topic"),
            lesson_id=data.get("lesson_id"),
            plan_id=data.get("plan_id"),
            subject=data.get("subject"),
            scheduled_date=data.get("scheduled_date"),
            interval_step=data.get("interval_step", 1),
            intervals_days=data.get("intervals_days"),
            sync_event_id=data.get("sync_event_id"),
            notes=data.get("notes"),
            reference_date=data.get("reference_date"),
        )
        return jsonify(
            {
                "status": "success",
                "created": created,
                "idempotent_replay": not created,
                "revision": revision,
            }
        ), (201 if created else 200)
    except RevisionSchedulerError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while scheduling revision", 500)


@revision_planning_bp.route("/<student_id>/revision-sessions/<int:revision_id>", methods=["PATCH"])
@require_auth()
def update_revision_session_route(student_id, revision_id):
    """Complete, reschedule, skip, miss, or cancel a revision task."""
    resolved_id, auth_err = resolve_authorized_student_id(student_id.strip())
    if auth_err:
        return auth_err

    data, body_err = parse_json_body()
    if body_err:
        return body_err

    action = (data.get("action") or "").strip().lower()
    if action not in ("complete", "reschedule", "skip", "miss", "cancel"):
        return error_response(
            "'action' must be one of: complete, reschedule, skip, miss, cancel", 400
        )

    db_path = current_app.config.get("DATABASE_PATH")
    try:
        if action == "complete":
            res = complete_revision(
                db_path,
                revision_id,
                resolved_id,
                is_admin=_is_admin(),
                actual_duration_minutes=data.get("actual_duration_minutes"),
                auto_schedule_next=bool(data.get("auto_schedule_next", True)),
                intervals_days=data.get("intervals_days"),
                reference_date=data.get("reference_date"),
            )
            return jsonify({"status": "success", **res}), 200
        if action == "reschedule":
            rev = reschedule_revision(
                db_path,
                revision_id,
                resolved_id,
                new_date=data.get("scheduled_date"),
                is_admin=_is_admin(),
                reference_date=data.get("reference_date"),
            )
            return jsonify({"status": "success", "revision": rev}), 200

        status_map = {"skip": "skipped", "miss": "missed", "cancel": "cancelled"}
        rev = update_revision_status(
            db_path,
            revision_id,
            resolved_id,
            status=status_map[action],
            is_admin=_is_admin(),
            reference_date=data.get("reference_date"),
        )
        return jsonify({"status": "success", "revision": rev}), 200
    except RevisionSchedulerError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while updating revision session", 500)


@revision_planning_bp.route("/<student_id>/study-plans/generate", methods=["POST"])
@require_auth()
def generate_study_plan_route(student_id):
    """Generate a deterministic, previewable study and revision plan."""
    resolved_id, auth_err = resolve_authorized_student_id(student_id.strip())
    if auth_err:
        return auth_err

    data, body_err = parse_json_body()
    if body_err:
        return body_err

    try:
        proposal = generate_study_plan_proposal(
            current_app.config.get("DATABASE_PATH"),
            resolved_id,
            title=data.get("title"),
            start_date=data.get("start_date"),
            end_date=data.get("end_date"),
            daily_study_minutes=data.get("daily_study_minutes", 60),
            session_duration_minutes=data.get("session_duration_minutes", 30),
            lesson_ids=data.get("lesson_ids"),
            include_due_revisions=bool(data.get("include_due_revisions", True)),
            save=bool(data.get("save", False)),
            allow_partial=bool(data.get("allow_partial", False)),
        )
        return jsonify({"status": "success", "plan_proposal": proposal}), (201 if not proposal["preview_only"] else 200)
    except StudyPlannerError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except RevisionSchedulerError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while generating study plan", 500)


@revision_planning_bp.route("/<student_id>/study-planning/analytics", methods=["GET"])
@require_auth()
def get_study_planning_analytics_route(student_id):
    """Return deterministic study plan, goal, session, and revision analytics."""
    resolved_id, auth_err = resolve_authorized_student_id(student_id.strip())
    if auth_err:
        return auth_err

    try:
        analytics = get_study_plan_analytics(
            current_app.config.get("DATABASE_PATH"),
            resolved_id,
            start_date=request.args.get("start_date"),
            end_date=request.args.get("end_date"),
            reference_date=request.args.get("reference_date"),
        )
        return jsonify({"status": "success", "analytics": analytics}), 200
    except RevisionSchedulerError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while computing planning analytics", 500)
