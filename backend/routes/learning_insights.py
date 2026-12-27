"""Authorized student learning insights, risk, and teacher-ready reporting routes."""

import re
import sqlite3
from flask import Blueprint, Response, current_app, g, jsonify, request
from services.authorization import require_auth, resolve_authorized_student_id
from services.learning_goals_service import (
    LearningGoalError,
    create_learning_goal,
    get_learning_goal_progress,
    list_student_learning_goals,
    update_learning_goal,
)
from services.learning_insights_service import (
    get_cohort_learning_overview,
    get_student_learning_overview,
    get_student_quiz_and_progress_trends,
    get_student_topic_performance,
)
from services.learning_reports_service import (
    build_cohort_report,
    build_student_report,
    export_rows_to_csv,
)
from services.learning_risk_service import evaluate_student_learning_risk
from services.validation import error_response, parse_json_body, parse_positive_int

learning_insights_bp = Blueprint("learning_insights", __name__, url_prefix="/api/insights")

_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9_.-]+")


def _safe_filename(prefix, student_id=None):
    if student_id:
        cleaned = _SAFE_FILENAME_RE.sub("_", student_id)[:64]
        return f"{prefix}_{cleaned}.csv"
    return f"{prefix}.csv"


@learning_insights_bp.route("/student/<student_id>", methods=["GET"])
@require_auth()
def student_learning_overview(student_id):
    """Return comprehensive student learning overview with paginated activity."""
    resolved_id, auth_err = resolve_authorized_student_id(student_id.strip())
    if auth_err:
        return auth_err

    page = 1
    if request.args.get("activity_page") is not None:
        page, err = parse_positive_int(request.args.get("activity_page"), "activity_page")
        if err:
            return error_response(err, 400)

    max_limit = int(current_app.config.get("MAX_ACTIVITY_PAGE_SIZE", 100))
    limit = int(current_app.config.get("DEFAULT_ACTIVITY_PAGE_SIZE", 20))
    if request.args.get("activity_limit") is not None:
        limit, err = parse_positive_int(request.args.get("activity_limit"), "activity_limit")
        if err:
            return error_response(err, 400)
        if limit > max_limit:
            return error_response(
                f"'activity_limit' cannot exceed maximum page size of {max_limit}", 400
            )

    ref_date = request.args.get("reference_date")
    try:
        payload = get_student_learning_overview(
            current_app.config.get("DATABASE_PATH"),
            resolved_id,
            activity_page=page,
            activity_limit=limit,
            reference_date=ref_date,
        )
    except ValueError:
        return error_response("'reference_date' must be YYYY-MM-DD", 400)
    except sqlite3.Error:
        return error_response("Database error while retrieving learning overview", 500)

    return jsonify({"status": "success", **payload}), 200


@learning_insights_bp.route("/student/<student_id>/trends", methods=["GET"])
@require_auth()
def student_learning_trends(student_id):
    """Return chronological quiz performance and activity trends."""
    resolved_id, auth_err = resolve_authorized_student_id(student_id.strip())
    if auth_err:
        return auth_err

    days = 30
    if request.args.get("days") is not None:
        days, err = parse_positive_int(request.args.get("days"), "days")
        if err:
            return error_response(err, 400)
        if days > 365:
            return error_response("'days' cannot exceed 365", 400)

    ref_date = request.args.get("reference_date")
    try:
        payload = get_student_quiz_and_progress_trends(
            current_app.config.get("DATABASE_PATH"),
            resolved_id,
            days=days,
            reference_date=ref_date,
        )
    except ValueError:
        return error_response("'reference_date' must be YYYY-MM-DD", 400)
    except sqlite3.Error:
        return error_response("Database error while retrieving learning trends", 500)

    return jsonify({"status": "success", **payload}), 200


@learning_insights_bp.route("/student/<student_id>/risk", methods=["GET"])
@require_auth()
def student_learning_risk(student_id):
    """Return explainable early-warning learning risk classification."""
    resolved_id, auth_err = resolve_authorized_student_id(student_id.strip())
    if auth_err:
        return auth_err

    ref_date = request.args.get("reference_date")
    try:
        payload = evaluate_student_learning_risk(
            current_app.config.get("DATABASE_PATH"),
            resolved_id,
            reference_date=ref_date,
        )
    except ValueError:
        return error_response("'reference_date' must be YYYY-MM-DD", 400)
    except sqlite3.Error:
        return error_response("Database error while evaluating learning risk", 500)

    return jsonify({"status": "success", **payload}), 200


@learning_insights_bp.route("/student/<student_id>/topics", methods=["GET"])
@require_auth()
def student_topic_performance(student_id):
    """Return topic-wise strengths, weaknesses, and quiz accuracy."""
    resolved_id, auth_err = resolve_authorized_student_id(student_id.strip())
    if auth_err:
        return auth_err

    try:
        payload = get_student_topic_performance(
            current_app.config.get("DATABASE_PATH"), resolved_id
        )
    except sqlite3.Error:
        return error_response("Database error while retrieving topic performance", 500)

    return jsonify({"status": "success", **payload}), 200


@learning_insights_bp.route("/student/<student_id>/report", methods=["GET"])
@require_auth()
def student_report(student_id):
    """Return teacher-ready student report in JSON or formula-safe CSV."""
    resolved_id, auth_err = resolve_authorized_student_id(student_id.strip())
    if auth_err:
        return auth_err

    fmt = (request.args.get("format") or "json").strip().lower()
    if fmt not in ("json", "csv"):
        return error_response("'format' must be 'json' or 'csv'", 400)

    ref_date = request.args.get("reference_date")
    try:
        report = build_student_report(
            current_app.config.get("DATABASE_PATH"),
            resolved_id,
            reference_date=ref_date,
        )
    except ValueError:
        return error_response("'reference_date' must be YYYY-MM-DD", 400)
    except sqlite3.Error:
        return error_response("Database error while generating student report", 500)

    if fmt == "csv":
        fieldnames = [
            "subject",
            "total_lessons",
            "completed_lessons",
            "completion_rate_percent",
            "quiz_attempts",
            "average_quiz_score",
            "incorrect_responses",
            "classification",
        ]
        csv_text = export_rows_to_csv(
            report["topics"],
            fieldnames,
            max_rows=int(current_app.config.get("CSV_EXPORT_MAX_ROWS", 5000)),
        )
        filename = _safe_filename("student_report", resolved_id)
        return Response(
            csv_text,
            status=200,
            mimetype="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    return jsonify({"status": "success", "report": report}), 200


@learning_insights_bp.route("/overview", methods=["GET"])
@require_auth(roles=["admin"])
def cohort_overview():
    """Return aggregate cohort learning statistics (admin only)."""
    limit = 50
    if request.args.get("limit") is not None:
        limit, err = parse_positive_int(request.args.get("limit"), "limit")
        if err:
            return error_response(err, 400)
        if limit > 200:
            return error_response("'limit' cannot exceed 200", 400)

    offset = 0
    if request.args.get("offset") is not None:
        raw_offset = request.args.get("offset", "").strip()
        if not raw_offset.isdigit():
            return error_response("'offset' must be a non-negative integer", 400)
        offset = int(raw_offset)

    try:
        payload = get_cohort_learning_overview(
            current_app.config.get("DATABASE_PATH"), limit=limit, offset=offset
        )
    except sqlite3.Error:
        return error_response("Database error while retrieving cohort overview", 500)

    return jsonify({"status": "success", **payload}), 200


@learning_insights_bp.route("/overview/report", methods=["GET"])
@require_auth(roles=["admin"])
def cohort_report():
    """Return cohort report with early-warning students in JSON or CSV (admin only)."""
    fmt = (request.args.get("format") or "json").strip().lower()
    if fmt not in ("json", "csv"):
        return error_response("'format' must be 'json' or 'csv'", 400)

    ref_date = request.args.get("reference_date")
    try:
        report = build_cohort_report(
            current_app.config.get("DATABASE_PATH"), reference_date=ref_date
        )
    except ValueError:
        return error_response("'reference_date' must be YYYY-MM-DD", 400)
    except sqlite3.Error:
        return error_response("Database error while generating cohort report", 500)

    if fmt == "csv":
        fieldnames = [
            "student_id",
            "has_activity",
            "completion_rate_percent",
            "average_quiz_score",
            "total_events",
            "risk_level",
            "risk_score",
            "needs_support",
        ]
        csv_text = export_rows_to_csv(
            report["students"],
            fieldnames,
            max_rows=int(current_app.config.get("CSV_EXPORT_MAX_ROWS", 5000)),
        )
        return Response(
            csv_text,
            status=200,
            mimetype="text/csv",
            headers={"Content-Disposition": 'attachment; filename="cohort_report.csv"'},
        )

    return jsonify({"status": "success", "report": report}), 200


@learning_insights_bp.route("/student/<student_id>/goals", methods=["GET"])
@require_auth()
def list_student_goals_route(student_id):
    """List learning goals for a student with optional status filter."""
    resolved_id, auth_err = resolve_authorized_student_id(student_id.strip())
    if auth_err:
        return auth_err
    status = request.args.get("status")
    ref_date = request.args.get("reference_date")
    try:
        goals = list_student_learning_goals(
            current_app.config.get("DATABASE_PATH"),
            resolved_id,
            status=status,
            reference_date=ref_date,
        )
    except LearningGoalError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except ValueError:
        return error_response("'reference_date' must be YYYY-MM-DD", 400)
    except sqlite3.Error:
        return error_response("Database error while listing learning goals", 500)
    return jsonify({"status": "success", "student_id": resolved_id, "goals": goals}), 200


@learning_insights_bp.route("/student/<student_id>/goals", methods=["POST"])
@require_auth()
def create_student_goal_route(student_id):
    """Create a measurable learning goal with optional deadline and milestones."""
    resolved_id, auth_err = resolve_authorized_student_id(student_id.strip())
    if auth_err:
        return auth_err
    data, err_resp = parse_json_body()
    if err_resp:
        return err_resp
    try:
        goal = create_learning_goal(
            current_app.config.get("DATABASE_PATH"),
            resolved_id,
            data,
            reference_date=data.get("reference_date"),
        )
    except LearningGoalError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while creating learning goal", 500)
    return jsonify({"status": "success", "goal": goal}), 201


@learning_insights_bp.route("/goals/<goal_id>", methods=["PUT"])
@require_auth()
def update_goal_route(goal_id):
    """Update a learning goal, its status, or milestone progress."""
    parsed_id, err = parse_positive_int(goal_id, "goal_id")
    if err:
        return error_response(err, 400)
    data, err_resp = parse_json_body()
    if err_resp:
        return err_resp
    student_id, auth_err = resolve_authorized_student_id(None)
    if auth_err:
        return auth_err
    acc = getattr(g, "auth_account", None)
    is_admin = bool(acc and acc.get("role") == "admin")
    try:
        goal = update_learning_goal(
            current_app.config.get("DATABASE_PATH"),
            parsed_id,
            student_id,
            data,
            is_admin=is_admin,
        )
    except LearningGoalError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while updating learning goal", 500)
    return jsonify({"status": "success", "goal": goal}), 200


@learning_insights_bp.route("/goals/<goal_id>/progress", methods=["GET"])
@require_auth()
def goal_progress_route(goal_id):
    """Retrieve milestone and history progress summary for one learning goal."""
    parsed_id, err = parse_positive_int(goal_id, "goal_id")
    if err:
        return error_response(err, 400)
    student_id, auth_err = resolve_authorized_student_id(None)
    if auth_err:
        return auth_err
    acc = getattr(g, "auth_account", None)
    is_admin = bool(acc and acc.get("role") == "admin")
    ref_date = request.args.get("reference_date")
    try:
        payload = get_learning_goal_progress(
            current_app.config.get("DATABASE_PATH"),
            parsed_id,
            student_id,
            is_admin=is_admin,
            reference_date=ref_date,
        )
    except LearningGoalError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except ValueError:
        return error_response("'reference_date' must be YYYY-MM-DD", 400)
    except sqlite3.Error:
        return error_response("Database error while retrieving goal progress", 500)
    return jsonify({"status": "success", **payload}), 200
