"""Round 7 Unified Learner Evidence API routes."""

import re
import sqlite3
from flask import Blueprint, Response, current_app, g, jsonify, request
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
from services.learner_reporting_service import (
    build_learner_activity_report,
    export_learner_activity_report_csv,
)
from services.learner_timeline_service import (
    build_learner_timeline,
    compare_learner_progress_periods,
    get_learner_progress_summary,
    get_topic_learning_history,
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


_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9_.-]+")


@learner_evidence_bp.route("/<student_id>/timeline", methods=["GET"])
def get_student_timeline_route(student_id):
    """Return chronological learner evidence timeline grouped by date."""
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
        payload = build_learner_timeline(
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
            include_recommendations=include_recs,
        )
        return jsonify({"status": "success", **payload}), 200
    except LearnerEvidenceError as exc:
        return error_response(exc.message, exc.status_code)
    except sqlite3.Error:
        return error_response("Database error while building learner timeline", 500)


@learner_evidence_bp.route("/<student_id>/learning-summary", methods=["GET"])
def get_student_learning_summary_route(student_id):
    """Return learning progress and consistency summary for a student."""
    resolved_id, auth_err = _authorize_student_or_internal_service(student_id)
    if auth_err:
        return auth_err

    include_recs, bool_err = _parse_bool_arg("include_recommendations", default=True)
    if bool_err:
        return bool_err

    try:
        payload = get_learner_progress_summary(
            current_app.config.get("DATABASE_PATH"),
            resolved_id,
            start_date=request.args.get("start_date"),
            end_date=request.args.get("end_date"),
            include_recommendations=include_recs,
        )
        return jsonify({"status": "success", **payload}), 200
    except LearnerEvidenceError as exc:
        return error_response(exc.message, exc.status_code)
    except sqlite3.Error:
        return error_response("Database error while computing learning summary", 500)


@learner_evidence_bp.route("/<student_id>/activity-report", methods=["GET"])
def get_student_activity_report_route(student_id):
    """Return evidence-backed learner activity report as JSON or CSV."""
    resolved_id, auth_err = _authorize_student_or_internal_service(student_id)
    if auth_err:
        return auth_err

    page, limit, page_err = _parse_pagination_args()
    if page_err:
        return page_err

    fmt = (request.args.get("format") or "json").strip().lower()
    if fmt not in ("json", "csv"):
        return error_response("'format' must be 'json' or 'csv'", 400)

    try:
        report = build_learner_activity_report(
            current_app.config.get("DATABASE_PATH"),
            resolved_id,
            page=page,
            limit=limit,
            subject=request.args.get("subject"),
            start_date=request.args.get("start_date"),
            end_date=request.args.get("end_date"),
        )
        if fmt == "csv":
            csv_body = export_learner_activity_report_csv(
                report, max_rows=current_app.config.get("CSV_EXPORT_MAX_ROWS", 5000)
            )
            safe_id = _SAFE_FILENAME_RE.sub("_", resolved_id)[:64]
            return Response(
                csv_body,
                status=200,
                mimetype="text/csv",
                headers={
                    "Content-Disposition": f'attachment; filename="activity_report_{safe_id}.csv"'
                },
            )
        return jsonify({"status": "success", "report": report}), 200
    except LearnerEvidenceError as exc:
        return error_response(exc.message, exc.status_code)
    except sqlite3.Error:
        return error_response("Database error while generating activity report", 500)


@learner_evidence_bp.route("/<student_id>/topic-history", methods=["GET"])
def get_student_topic_history_route(student_id):
    """Return topic-level historical progression and deltas for a student."""
    resolved_id, auth_err = _authorize_student_or_internal_service(student_id)
    if auth_err:
        return auth_err

    try:
        payload = get_topic_learning_history(
            current_app.config.get("DATABASE_PATH"),
            resolved_id,
            subject=request.args.get("subject"),
            start_date=request.args.get("start_date"),
            end_date=request.args.get("end_date"),
        )
        return jsonify({"status": "success", **payload}), 200
    except LearnerEvidenceError as exc:
        return error_response(exc.message, exc.status_code)
    except sqlite3.Error:
        return error_response("Database error while retrieving topic history", 500)


@learner_evidence_bp.route("/<student_id>/progress-comparison", methods=["GET"])
def get_student_progress_comparison_route(student_id):
    """Compare current and previous learning periods for a student."""
    resolved_id, auth_err = _authorize_student_or_internal_service(student_id)
    if auth_err:
        return auth_err

    try:
        payload = compare_learner_progress_periods(
            current_app.config.get("DATABASE_PATH"),
            resolved_id,
            start_date=request.args.get("start_date"),
            end_date=request.args.get("end_date"),
            compare_start_date=request.args.get("compare_start_date"),
            compare_end_date=request.args.get("compare_end_date"),
        )
        return jsonify({"status": "success", **payload}), 200
    except LearnerEvidenceError as exc:
        return error_response(exc.message, exc.status_code)
    except sqlite3.Error:
        return error_response("Database error while comparing learning periods", 500)
