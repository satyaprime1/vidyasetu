"""Round 9 Integration Health and Learning Data Governance API routes."""

import sqlite3
from flask import Blueprint, current_app, g, jsonify, request
from services.authorization import (
    require_admin_or_internal_service,
    require_auth,
    resolve_authorized_student_id,
)
from services.data_governance_service import (
    DataGovernanceError,
    get_retention_policy,
    list_data_governance_audit,
    preview_student_data_governance,
    update_retention_policy,
)
from services.integration_health_service import (
    IntegrationHealthError,
    get_integration_health_summary,
    list_integration_events,
    record_integration_event,
    resolve_integration_event,
)
from services.validation import error_response, parse_json_body, parse_positive_int

governance_bp = Blueprint("governance", __name__, url_prefix="/api/v1")


def _actor_id():
    if getattr(g, "auth_service", False):
        return "internal_service"
    account = getattr(g, "auth_account", None)
    return account.get("account_id") if account else "unknown"


def _parse_pagination():
    page = 1
    if request.args.get("page") is not None:
        page, err = parse_positive_int(request.args.get("page"), "page")
        if err:
            return None, None, error_response(err, 400)
    max_limit = int(current_app.config.get("MAX_PAGE_SIZE", 100))
    limit = int(current_app.config.get("DEFAULT_PAGE_SIZE", 20))
    if request.args.get("limit") is not None:
        limit, err = parse_positive_int(request.args.get("limit"), "limit")
        if err:
            return None, None, error_response(err, 400)
        if limit > max_limit:
            return None, None, error_response(f"'limit' cannot exceed {max_limit}", 400)
    return page, limit, None


@governance_bp.route("/integrations/events", methods=["POST"])
@require_admin_or_internal_service()
def record_integration_event_route():
    data, body_err = parse_json_body()
    if body_err:
        return body_err
    try:
        ev, created = record_integration_event(current_app.config.get("DATABASE_PATH"), data)
        return jsonify(
            {"status": "success", "created": created, "idempotent_replay": not created, "event": ev}
        ), (201 if created else 200)
    except IntegrationHealthError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while recording integration event", 500)


@governance_bp.route("/integrations/events", methods=["GET"])
@require_admin_or_internal_service()
def list_integration_events_route():
    page, limit, page_err = _parse_pagination()
    if page_err:
        return page_err
    try:
        res = list_integration_events(
            current_app.config.get("DATABASE_PATH"),
            provider_name=request.args.get("provider_name"),
            status=request.args.get("status"),
            page=page,
            limit=limit,
        )
        return jsonify({"status": "success", **res}), 200
    except IntegrationHealthError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while listing integration events", 500)


@governance_bp.route("/integrations/health", methods=["GET"])
@require_admin_or_internal_service()
def integration_health_route():
    try:
        summary = get_integration_health_summary(
            current_app.config.get("DATABASE_PATH"),
            provider_name=request.args.get("provider_name"),
        )
        return jsonify({"status": "success", "integration_health": summary}), 200
    except sqlite3.Error:
        return error_response("Database error while computing integration health", 500)


@governance_bp.route("/integrations/events/<int:event_row_id>/resolve", methods=["PATCH"])
@require_admin_or_internal_service()
def resolve_integration_event_route(event_row_id):
    data = request.get_json(silent=True) if request.is_json else {}
    if not isinstance(data, dict):
        data = {}
    try:
        ev = resolve_integration_event(
            current_app.config.get("DATABASE_PATH"),
            event_row_id,
            resolution_notes=data.get("resolution_notes"),
        )
        return jsonify({"status": "success", "event": ev}), 200
    except IntegrationHealthError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while resolving integration event", 500)


@governance_bp.route("/governance/retention-policy", methods=["GET"])
@require_auth(roles={"admin"})
def get_retention_policy_route():
    try:
        policy = get_retention_policy(current_app.config.get("DATABASE_PATH"))
        return jsonify({"status": "success", "policy": policy}), 200
    except sqlite3.Error:
        return error_response("Database error while retrieving retention policy", 500)


@governance_bp.route("/governance/retention-policy", methods=["PUT"])
@require_auth(roles={"admin"})
def update_retention_policy_route():
    data, body_err = parse_json_body()
    if body_err:
        return body_err
    try:
        policy = update_retention_policy(
            current_app.config.get("DATABASE_PATH"), data, updated_by=_actor_id()
        )
        return jsonify({"status": "success", "policy": policy}), 200
    except DataGovernanceError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while updating retention policy", 500)


@governance_bp.route("/governance/students/<student_id>/preview", methods=["GET"])
@require_auth()
def preview_student_governance_route(student_id):
    resolved_id, auth_err = resolve_authorized_student_id(student_id.strip())
    if auth_err:
        return auth_err
    try:
        preview = preview_student_data_governance(
            current_app.config.get("DATABASE_PATH"),
            resolved_id,
            actor_id=_actor_id(),
            reference_date=request.args.get("reference_date"),
        )
        return jsonify({"status": "success", "governance_preview": preview}), 200
    except ValueError:
        return error_response("'reference_date' must be a valid YYYY-MM-DD date", 400)
    except sqlite3.Error:
        return error_response("Database error while previewing data governance", 500)


@governance_bp.route("/governance/audit-log", methods=["GET"])
@require_auth(roles={"admin"})
def list_governance_audit_route():
    page, limit, page_err = _parse_pagination()
    if page_err:
        return page_err
    try:
        res = list_data_governance_audit(
            current_app.config.get("DATABASE_PATH"),
            student_id=request.args.get("student_id"),
            page=page,
            limit=limit,
        )
        return jsonify({"status": "success", **res}), 200
    except sqlite3.Error:
        return error_response("Database error while retrieving governance audit log", 500)
