"""REST API routes for personalized study plans, goals, sessions, and analytics."""

import sqlite3
from flask import Blueprint, current_app, g, jsonify, request
from services.authorization import require_auth, resolve_authorized_student_id
from services.study_analytics import (
    get_student_study_analytics,
    get_student_study_goals_progress,
)
from services.study_planner import (
    StudyPlannerError,
    create_study_plan,
    create_study_session,
    get_study_plan,
    get_upcoming_sessions,
    list_plan_sessions,
    list_student_study_plans,
    transition_study_session,
    update_study_plan,
    update_study_session,
)
from services.validation import error_response, parse_json_body, parse_positive_int

study_plans_bp = Blueprint("study_plans", __name__, url_prefix="/api")


def _is_admin():
    acc = getattr(g, "auth_account", None)
    return bool(acc and acc.get("role") == "admin")


@study_plans_bp.route("/study-plans", methods=["POST"])
@require_auth()
def create_plan_route():
    """Create a personalized study plan and optional daily/weekly goals."""
    data, err_resp = parse_json_body()
    if err_resp:
        return err_resp

    student_id, auth_err = resolve_authorized_student_id(data.get("student_id"))
    if auth_err:
        return auth_err

    try:
        plan = create_study_plan(current_app.config.get("DATABASE_PATH"), student_id, data)
    except StudyPlannerError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while creating study plan", 500)

    return jsonify({"status": "success", "study_plan": plan}), 201


@study_plans_bp.route("/students/<student_id>/study-plans", methods=["GET"])
@require_auth()
def list_student_plans_route(student_id):
    """Retrieve all study plans belonging to a student."""
    resolved_id, auth_err = resolve_authorized_student_id(student_id.strip())
    if auth_err:
        return auth_err

    status = request.args.get("status")
    try:
        plans = list_student_study_plans(
            current_app.config.get("DATABASE_PATH"), resolved_id, status=status
        )
    except StudyPlannerError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while listing study plans", 500)

    return (
        jsonify({"status": "success", "student_id": resolved_id, "study_plans": plans}),
        200,
    )


@study_plans_bp.route("/study-plans/<plan_id>", methods=["GET"])
@require_auth()
def get_plan_route(plan_id):
    """Retrieve one study plan owned by the authenticated student."""
    parsed_id, err = parse_positive_int(plan_id, "plan_id")
    if err:
        return error_response(err, 400)

    student_id, auth_err = resolve_authorized_student_id(None)
    if auth_err:
        return auth_err

    try:
        plan = get_study_plan(
            current_app.config.get("DATABASE_PATH"),
            parsed_id,
            student_id,
            is_admin=_is_admin(),
        )
    except StudyPlannerError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while retrieving study plan", 500)

    return jsonify({"status": "success", "study_plan": plan}), 200


@study_plans_bp.route("/study-plans/<plan_id>", methods=["PATCH"])
@require_auth()
def update_plan_route(plan_id):
    """Update a study plan or transition its status."""
    parsed_id, err = parse_positive_int(plan_id, "plan_id")
    if err:
        return error_response(err, 400)

    data, err_resp = parse_json_body()
    if err_resp:
        return err_resp

    student_id, auth_err = resolve_authorized_student_id(None)
    if auth_err:
        return auth_err

    try:
        plan = update_study_plan(
            current_app.config.get("DATABASE_PATH"),
            parsed_id,
            student_id,
            data,
            is_admin=_is_admin(),
        )
    except StudyPlannerError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while updating study plan", 500)

    return jsonify({"status": "success", "study_plan": plan}), 200


@study_plans_bp.route("/study-plans/<plan_id>/sessions", methods=["POST"])
@require_auth()
def create_session_route(plan_id):
    """Schedule a study session inside a study plan."""
    parsed_id, err = parse_positive_int(plan_id, "plan_id")
    if err:
        return error_response(err, 400)

    data, err_resp = parse_json_body()
    if err_resp:
        return err_resp

    student_id, auth_err = resolve_authorized_student_id(None)
    if auth_err:
        return auth_err

    try:
        session = create_study_session(
            current_app.config.get("DATABASE_PATH"),
            parsed_id,
            student_id,
            data,
            is_admin=_is_admin(),
            min_minutes=int(current_app.config.get("STUDY_SESSION_MIN_MINUTES", 5)),
            max_minutes=int(current_app.config.get("STUDY_SESSION_MAX_MINUTES", 480)),
        )
    except StudyPlannerError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while creating study session", 500)

    return jsonify({"status": "success", "session": session}), 201


@study_plans_bp.route("/study-plans/<plan_id>/sessions", methods=["GET"])
@require_auth()
def list_sessions_route(plan_id):
    """List paginated study sessions for a study plan."""
    parsed_id, err = parse_positive_int(plan_id, "plan_id")
    if err:
        return error_response(err, 400)

    student_id, auth_err = resolve_authorized_student_id(None)
    if auth_err:
        return auth_err

    page = 1
    if request.args.get("page") is not None:
        page, err = parse_positive_int(request.args.get("page"), "page")
        if err:
            return error_response(err, 400)

    limit = 20
    if request.args.get("limit") is not None:
        limit, err = parse_positive_int(request.args.get("limit"), "limit")
        if err:
            return error_response(err, 400)
        if limit > 100:
            return error_response("'limit' cannot exceed 100", 400)

    status = request.args.get("status")
    try:
        payload = list_plan_sessions(
            current_app.config.get("DATABASE_PATH"),
            parsed_id,
            student_id,
            is_admin=_is_admin(),
            status=status,
            page=page,
            limit=limit,
        )
    except StudyPlannerError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while listing study sessions", 500)

    return jsonify({"status": "success", **payload}), 200


@study_plans_bp.route("/study-sessions/<session_id>", methods=["PATCH"])
@require_auth()
def update_session_route(session_id):
    """Reschedule or skip/cancel a study session."""
    parsed_id, err = parse_positive_int(session_id, "session_id")
    if err:
        return error_response(err, 400)

    data, err_resp = parse_json_body()
    if err_resp:
        return err_resp

    student_id, auth_err = resolve_authorized_student_id(None)
    if auth_err:
        return auth_err

    try:
        session = update_study_session(
            current_app.config.get("DATABASE_PATH"),
            parsed_id,
            student_id,
            data,
            is_admin=_is_admin(),
            min_minutes=int(current_app.config.get("STUDY_SESSION_MIN_MINUTES", 5)),
            max_minutes=int(current_app.config.get("STUDY_SESSION_MAX_MINUTES", 480)),
        )
    except StudyPlannerError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while updating study session", 500)

    return jsonify({"status": "success", "session": session}), 200


def _handle_session_transition(session_id, action):
    parsed_id, err = parse_positive_int(session_id, "session_id")
    if err:
        return error_response(err, 400)

    student_id, auth_err = resolve_authorized_student_id(None)
    if auth_err:
        return auth_err

    try:
        session = transition_study_session(
            current_app.config.get("DATABASE_PATH"),
            parsed_id,
            student_id,
            action,
            is_admin=_is_admin(),
            max_minutes=int(current_app.config.get("STUDY_SESSION_MAX_MINUTES", 480)),
        )
    except StudyPlannerError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response(f"Database error while executing session {action}", 500)

    return jsonify({"status": "success", "session": session}), 200


@study_plans_bp.route("/study-sessions/<session_id>/start", methods=["POST"])
@require_auth()
def start_session_route(session_id):
    return _handle_session_transition(session_id, "start")


@study_plans_bp.route("/study-sessions/<session_id>/pause", methods=["POST"])
@require_auth()
def pause_session_route(session_id):
    return _handle_session_transition(session_id, "pause")


@study_plans_bp.route("/study-sessions/<session_id>/resume", methods=["POST"])
@require_auth()
def resume_session_route(session_id):
    return _handle_session_transition(session_id, "resume")


@study_plans_bp.route("/study-sessions/<session_id>/complete", methods=["POST"])
@require_auth()
def complete_session_route(session_id):
    return _handle_session_transition(session_id, "complete")


@study_plans_bp.route("/students/<student_id>/study-goals", methods=["GET"])
@require_auth()
def get_study_goals_route(student_id):
    """Retrieve daily and weekly learning goal progress derived from verified SQLite records."""
    resolved_id, auth_err = resolve_authorized_student_id(student_id.strip())
    if auth_err:
        return auth_err

    ref_date = request.args.get("reference_date")
    try:
        goals = get_student_study_goals_progress(
            current_app.config.get("DATABASE_PATH"),
            resolved_id,
            reference_date=ref_date,
        )
    except ValueError:
        return error_response("'reference_date' must be YYYY-MM-DD", 400)
    except sqlite3.Error:
        return error_response("Database error while computing study goals", 500)

    return jsonify({"status": "success", **goals}), 200


@study_plans_bp.route("/students/<student_id>/study-planner/upcoming", methods=["GET"])
@require_auth()
def get_upcoming_sessions_route(student_id):
    """Retrieve upcoming, today's, overdue sessions, weekly schedule, and reminders."""
    resolved_id, auth_err = resolve_authorized_student_id(student_id.strip())
    if auth_err:
        return auth_err

    ref_date = request.args.get("reference_date")
    try:
        payload = get_upcoming_sessions(
            current_app.config.get("DATABASE_PATH"),
            resolved_id,
            reference_date=ref_date,
            reminder_lead_minutes=int(
                current_app.config.get("STUDY_REMINDER_LEAD_MINUTES", 30)
            ),
        )
    except ValueError:
        return error_response("'reference_date' must be YYYY-MM-DD", 400)
    except sqlite3.Error:
        return error_response("Database error while retrieving upcoming sessions", 500)

    return jsonify({"status": "success", **payload}), 200


@study_plans_bp.route("/students/<student_id>/study-planner/overview", methods=["GET"])
@require_auth()
def get_study_planner_overview_route(student_id):
    """Retrieve complete study planner dashboard (plans, upcoming, goals, analytics)."""
    resolved_id, auth_err = resolve_authorized_student_id(student_id.strip())
    if auth_err:
        return auth_err

    ref_date = request.args.get("reference_date")
    db_path = current_app.config.get("DATABASE_PATH")
    threshold = float(current_app.config.get("REVISION_SCORE_THRESHOLD", 60.0))
    try:
        plans = list_student_study_plans(db_path, resolved_id)
        upcoming = get_upcoming_sessions(
            db_path,
            resolved_id,
            reference_date=ref_date,
            reminder_lead_minutes=int(
                current_app.config.get("STUDY_REMINDER_LEAD_MINUTES", 30)
            ),
        )
        analytics = get_student_study_analytics(
            db_path,
            resolved_id,
            reference_date=ref_date,
            revision_threshold=threshold,
        )
    except ValueError:
        return error_response("'reference_date' must be YYYY-MM-DD", 400)
    except sqlite3.Error:
        return error_response("Database error while loading study planner overview", 500)

    return (
        jsonify(
            {
                "status": "success",
                "student_id": resolved_id,
                "study_plans": plans,
                "schedule": upcoming,
                "analytics": analytics,
            }
        ),
        200,
    )
