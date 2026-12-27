"""Unified Notification and Event Management API routes."""

import sqlite3
from flask import Blueprint, current_app, g, jsonify, request
from services.authorization import (
    authenticate_request,
    has_valid_internal_service_key,
    is_auth_required,
    resolve_authorized_student_id,
)
from services.notification_service import (
    NotificationError,
    create_notification,
    get_notification_preferences,
    list_student_notifications,
    mark_all_notifications_read,
    mark_notification_read,
    sync_student_notifications_from_events,
    update_notification_preferences,
)
from services.validation import error_response, parse_json_body, parse_positive_int

notifications_bp = Blueprint("notifications", __name__, url_prefix="/api/v1/students")


def _authorize_student_or_internal(requested_student_id):
    cleaned = (requested_student_id or "").strip()
    if not cleaned:
        return None, error_response("'student_id' must be a non-empty string", 400)
    if not is_auth_required():
        return cleaned, None
    if has_valid_internal_service_key():
        g.auth_service = True
        return cleaned, None
    _, err_resp = authenticate_request()
    if err_resp:
        return None, err_resp
    return resolve_authorized_student_id(cleaned)


def _is_admin():
    account = getattr(g, "auth_account", None)
    return bool(account and account.get("role") == "admin")


@notifications_bp.route("/<student_id>/notifications", methods=["GET"])
def list_notifications_route(student_id):
    resolved_id, auth_err = _authorize_student_or_internal(student_id)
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
            return error_response(f"'limit' cannot exceed {max_limit}", 400)

    unread_only = (request.args.get("unread_only") or "false").strip().lower() in ("true", "1")
    try:
        res = list_student_notifications(
            current_app.config.get("DATABASE_PATH"),
            resolved_id,
            unread_only=unread_only,
            notification_type=request.args.get("notification_type"),
            page=page,
            limit=limit,
        )
        return jsonify({"status": "success", **res}), 200
    except NotificationError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while retrieving notifications", 500)


@notifications_bp.route("/<student_id>/notifications/sync", methods=["POST"])
def sync_notifications_route(student_id):
    resolved_id, auth_err = _authorize_student_or_internal(student_id)
    if auth_err:
        return auth_err

    data = request.get_json(silent=True) if request.is_json else {}
    if not isinstance(data, dict):
        data = {}

    db_path = current_app.config.get("DATABASE_PATH")
    try:
        if "notification_type" in data and "title" in data and "message" in data:
            res = create_notification(
                db_path,
                resolved_id,
                notification_type=data.get("notification_type"),
                title=data.get("title"),
                message=data.get("message"),
                priority=data.get("priority", "normal"),
                source_table=data.get("source_table"),
                source_id=data.get("source_id"),
                dedup_key=data.get("dedup_key"),
            )
            return jsonify({"status": "success", **res}), (201 if res["created"] else 200)

        sync_res = sync_student_notifications_from_events(
            db_path,
            resolved_id,
            reference_date=data.get("reference_date"),
        )
        return jsonify({"status": "success", **sync_res}), 200
    except NotificationError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while syncing notifications", 500)


@notifications_bp.route("/<student_id>/notifications/<int:notification_id>/read", methods=["PATCH"])
def mark_notification_read_route(student_id, notification_id):
    resolved_id, auth_err = _authorize_student_or_internal(student_id)
    if auth_err:
        return auth_err
    try:
        notif = mark_notification_read(
            current_app.config.get("DATABASE_PATH"),
            notification_id,
            resolved_id,
            is_admin=_is_admin(),
        )
        return jsonify({"status": "success", "notification": notif}), 200
    except NotificationError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while updating notification", 500)


@notifications_bp.route("/<student_id>/notifications/read-all", methods=["POST"])
def mark_all_notifications_read_route(student_id):
    resolved_id, auth_err = _authorize_student_or_internal(student_id)
    if auth_err:
        return auth_err
    try:
        res = mark_all_notifications_read(current_app.config.get("DATABASE_PATH"), resolved_id)
        return jsonify({"status": "success", **res}), 200
    except sqlite3.Error:
        return error_response("Database error while marking notifications read", 500)


@notifications_bp.route("/<student_id>/notification-preferences", methods=["GET"])
def get_notification_preferences_route(student_id):
    resolved_id, auth_err = _authorize_student_or_internal(student_id)
    if auth_err:
        return auth_err
    try:
        prefs = get_notification_preferences(current_app.config.get("DATABASE_PATH"), resolved_id)
        return jsonify({"status": "success", "preferences": prefs}), 200
    except sqlite3.Error:
        return error_response("Database error while retrieving notification preferences", 500)


@notifications_bp.route("/<student_id>/notification-preferences", methods=["PUT"])
def update_notification_preferences_route(student_id):
    resolved_id, auth_err = _authorize_student_or_internal(student_id)
    if auth_err:
        return auth_err
    data, body_err = parse_json_body()
    if body_err:
        return body_err
    try:
        prefs = update_notification_preferences(
            current_app.config.get("DATABASE_PATH"), resolved_id, data
        )
        return jsonify({"status": "success", "preferences": prefs}), 200
    except NotificationError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while updating notification preferences", 500)
