"""Round 7 Unified Learner Evidence API routes."""

import sqlite3
from flask import Blueprint, current_app, g, jsonify, request
from services.authorization import (
    authenticate_request,
    has_valid_internal_service_key,
    is_auth_required,
    resolve_authorized_student_id,
)
from services.learner_evidence_service import (
    LearnerEvidenceError,
    get_learner_evidence_by_topic,
    get_learner_evidence_history,
    get_learner_evidence_summary,
    list_supported_evidence_types,
    query_learner_evidence,
)
from services.validation import error_response, parse_positive_int

learner_evidence_bp = Blueprint("learner_evidence", __name__, url_prefix="/api/v1/students")


def _authorize_student_or_internal_service(requested_student_id):
    """Allow valid internal service key or authenticated student/admin owner."""
    cleaned_id = (requested_student_id or "").strip()
    if not cleaned_id:
        return None, error_response("'student_id' must be a non-empty string", 400)

    if not is_auth_required():
        return cleaned_id, None

    if has_valid_internal_service_key():
        g.auth_service = True
        return cleaned_id, None

    _, err_resp = authenticate_request()
    if err_resp:
        return None, err_resp

    return resolve_authorized_student_id(cleaned_id)


def _parse_bool_arg(name, default=False):
    raw = request.args.get(name)
    if raw is None:
        return default, None
    lowered = raw.strip().lower()
    if lowered in ("true", "1", "yes"):
        return True, None
    if lowered in ("false", "0", "no"):
        return False, None
    return None, error_response(f"'{name}' must be a boolean ('true' or 'false')", 400)


def _parse_pagination_args():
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
            return None, None, error_response(
                f"'limit' cannot exceed maximum page size of {max_limit}", 400
            )
    return page, limit, None


@learner_evidence_bp.route("/<student_id>/evidence", methods=["GET"])
def get_student_evidence(student_id):
    """Return filtered, paginated unified learner evidence."""
    resolved_id, auth_err = _authorize_student_or_internal_service(student_id)
    if auth_err:
        return auth_err

    page, limit, page_err = _parse_pagination_args()
    if page_err:
        return page_err

    include_recs, bool_err = _parse_bool_arg("include_recommendations", default=False)
    if bool_err:
        return bool_err

    try:
        payload = query_learner_evidence(
            current_app.config.get("DATABASE_PATH"),
            resolved_id,
            page=page,
            limit=limit,
            evidence_type=request.args.get("evidence_type"),
            source_table=request.args.get("source_table"),
            lesson_id=request.args.get("lesson_id"),
            subject=request.args.get("subject"),
            start_date=request.args.get("start_date"),
            end_date=request.args.get("end_date"),
            sort_order=request.args.get("sort_order", "desc"),
            include_recommendations=include_recs,
        )
        return jsonify({"status": "success", **payload}), 200
    except LearnerEvidenceError as exc:
        return error_response(exc.message, exc.status_code)
    except sqlite3.Error:
        return error_response("Database error while retrieving learner evidence", 500)


@learner_evidence_bp.route("/<student_id>/evidence/summary", methods=["GET"])
def get_student_evidence_summary_route(student_id):
    """Return aggregated summary across all learner evidence sources."""
    resolved_id, auth_err = _authorize_student_or_internal_service(student_id)
    if auth_err:
        return auth_err

    include_recs, bool_err = _parse_bool_arg("include_recommendations", default=True)
    if bool_err:
        return bool_err

    try:
        summary = get_learner_evidence_summary(
            current_app.config.get("DATABASE_PATH"),
            resolved_id,
            start_date=request.args.get("start_date"),
            end_date=request.args.get("end_date"),
            include_recommendations=include_recs,
        )
        return jsonify({"status": "success", "summary": summary}), 200
    except LearnerEvidenceError as exc:
        return error_response(exc.message, exc.status_code)
    except sqlite3.Error:
        return error_response("Database error while summarizing learner evidence", 500)


@learner_evidence_bp.route("/<student_id>/evidence/history", methods=["GET"])
def get_student_evidence_history_route(student_id):
    """Return chronological learner evidence timeline."""
    resolved_id, auth_err = _authorize_student_or_internal_service(student_id)
    if auth_err:
        return auth_err

    page, limit, page_err = _parse_pagination_args()
    if page_err:
        return page_err

    try:
        history = get_learner_evidence_history(
            current_app.config.get("DATABASE_PATH"),
            resolved_id,
            page=page,
            limit=limit,
            evidence_type=request.args.get("evidence_type"),
            lesson_id=request.args.get("lesson_id"),
            subject=request.args.get("subject"),
            start_date=request.args.get("start_date"),
            end_date=request.args.get("end_date"),
            sort_order=request.args.get("sort_order", "desc"),
        )
        return jsonify({"status": "success", **history}), 200
    except LearnerEvidenceError as exc:
        return error_response(exc.message, exc.status_code)
    except sqlite3.Error:
        return error_response("Database error while retrieving learner evidence history", 500)


@learner_evidence_bp.route("/<student_id>/evidence/topics", methods=["GET"])
def get_student_evidence_topics_route(student_id):
    """Return learner evidence aggregated by subject and topic."""
    resolved_id, auth_err = _authorize_student_or_internal_service(student_id)
    if auth_err:
        return auth_err

    try:
        topics = get_learner_evidence_by_topic(
            current_app.config.get("DATABASE_PATH"),
            resolved_id,
            subject=request.args.get("subject"),
            start_date=request.args.get("start_date"),
            end_date=request.args.get("end_date"),
        )
        return jsonify({"status": "success", **topics}), 200
    except LearnerEvidenceError as exc:
        return error_response(exc.message, exc.status_code)
    except sqlite3.Error:
        return error_response("Database error while aggregating learner evidence by topic", 500)


@learner_evidence_bp.route("/<student_id>/evidence/types", methods=["GET"])
def get_student_evidence_types_route(student_id):
    """Return supported learner evidence types and source mappings."""
    _, auth_err = _authorize_student_or_internal_service(student_id)
    if auth_err:
        return auth_err

    return jsonify(
        {
            "status": "success",
            "evidence_types": list_supported_evidence_types(),
        }
    ), 200
