"""Round 7 Assessment, Question Bank, Attempt, Evaluation, Result & Review Routes."""

import sqlite3
from flask import Blueprint, current_app, g, jsonify, request
from services.answer_evaluation_service import submit_evaluations
from services.assessment_analytics_service import get_assessment_analytics
from services.assessment_attempt_service import (
    save_attempt_answers,
    start_or_resume_attempt,
    submit_attempt,
)
from services.assessment_result_service import (
    get_attempt_result,
    publish_attempt_result,
)
from services.assessment_review_service import (
    request_answer_review,
    resolve_answer_review,
)
from services.assessment_service import (
    create_assessment,
    get_assessment_details,
    list_assessments,
    update_assessment,
)
from services.authorization import (
    has_valid_internal_service_key,
    require_admin_or_internal_service,
    require_auth,
    resolve_authorized_student_id,
)
from services.question_bank_service import (
    AssessmentDomainError,
    create_question,
    list_questions,
    update_question,
)
from services.validation import error_response, parse_json_body, parse_positive_int

assessments_bp = Blueprint("assessments", __name__, url_prefix="/api/v1")


def _is_admin():
    account = getattr(g, "auth_account", None)
    return bool(account and account.get("role") == "admin")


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


@assessments_bp.route("/question-bank", methods=["POST"])
@require_auth(roles={"admin"})
def create_question_route():
    data, body_err = parse_json_body()
    if body_err:
        return body_err
    try:
        q = create_question(current_app.config.get("DATABASE_PATH"), data, created_by=_actor_id())
        return jsonify({"status": "success", "question": q}), 201
    except AssessmentDomainError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while creating question", 500)


@assessments_bp.route("/question-bank", methods=["GET"])
@require_admin_or_internal_service()
def list_questions_route():
    page, limit, page_err = _parse_pagination()
    if page_err:
        return page_err
    active_only = (request.args.get("active_only") or "true").strip().lower() in ("true", "1")
    try:
        res = list_questions(
            current_app.config.get("DATABASE_PATH"),
            subject=request.args.get("subject"),
            topic=request.args.get("topic"),
            difficulty=request.args.get("difficulty"),
            question_type=request.args.get("question_type"),
            active_only=active_only,
            page=page,
            limit=limit,
            include_answer_key=True,
        )
        return jsonify({"status": "success", **res}), 200
    except AssessmentDomainError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while listing questions", 500)


@assessments_bp.route("/question-bank/<int:question_id>", methods=["PATCH"])
@require_auth(roles={"admin"})
def update_question_route(question_id):
    data, body_err = parse_json_body()
    if body_err:
        return body_err
    try:
        q = update_question(current_app.config.get("DATABASE_PATH"), question_id, data)
        return jsonify({"status": "success", "question": q}), 200
    except AssessmentDomainError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while updating question", 500)


@assessments_bp.route("/assessments", methods=["POST"])
@require_auth(roles={"admin"})
def create_assessment_route():
    data, body_err = parse_json_body()
    if body_err:
        return body_err
    try:
        assessment = create_assessment(
            current_app.config.get("DATABASE_PATH"), data, created_by=_actor_id()
        )
        return jsonify({"status": "success", "assessment": assessment}), 201
    except AssessmentDomainError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while creating assessment", 500)


@assessments_bp.route("/assessments", methods=["GET"])
@require_auth()
def list_assessments_route():
    page, limit, page_err = _parse_pagination()
    if page_err:
        return page_err
    try:
        res = list_assessments(
            current_app.config.get("DATABASE_PATH"),
            is_admin=_is_admin(),
            subject=request.args.get("subject"),
            status=request.args.get("status"),
            page=page,
            limit=limit,
        )
        return jsonify({"status": "success", **res}), 200
    except AssessmentDomainError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while listing assessments", 500)


@assessments_bp.route("/assessments/<int:assessment_id>", methods=["GET"])
@require_auth()
def get_assessment_route(assessment_id):
    try:
        assessment = get_assessment_details(
            current_app.config.get("DATABASE_PATH"), assessment_id, is_admin=_is_admin()
        )
        return jsonify({"status": "success", "assessment": assessment}), 200
    except AssessmentDomainError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while retrieving assessment", 500)


@assessments_bp.route("/assessments/<int:assessment_id>", methods=["PATCH"])
@require_auth(roles={"admin"})
def update_assessment_route(assessment_id):
    data, body_err = parse_json_body()
    if body_err:
        return body_err
    try:
        assessment = update_assessment(current_app.config.get("DATABASE_PATH"), assessment_id, data)
        return jsonify({"status": "success", "assessment": assessment}), 200
    except AssessmentDomainError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while updating assessment", 500)


@assessments_bp.route("/assessments/<int:assessment_id>/attempts", methods=["POST"])
@require_auth()
def start_attempt_route(assessment_id):
    data = request.get_json(silent=True) if request.is_json else {}
    if not isinstance(data, dict):
        data = {}
    student_id, auth_err = resolve_authorized_student_id(data.get("student_id"))
    if auth_err:
        return auth_err
    try:
        attempt, created = start_or_resume_attempt(
            current_app.config.get("DATABASE_PATH"),
            assessment_id,
            student_id,
            sync_event_id=data.get("sync_event_id"),
        )
        return jsonify({"status": "success", "created": created, "attempt": attempt}), (201 if created else 200)
    except AssessmentDomainError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while starting attempt", 500)


@assessments_bp.route("/assessments/attempts/<int:attempt_id>/answers", methods=["POST"])
@require_auth()
def save_answers_route(attempt_id):
    data, body_err = parse_json_body()
    if body_err:
        return body_err
    student_id, auth_err = resolve_authorized_student_id(data.get("student_id"))
    if auth_err:
        return auth_err
    try:
        res = save_attempt_answers(
            current_app.config.get("DATABASE_PATH"),
            attempt_id,
            student_id,
            data.get("answers"),
            sync_event_id=data.get("sync_event_id"),
            is_admin=_is_admin(),
        )
        return jsonify({"status": "success", **res}), 200
    except AssessmentDomainError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while saving answers", 500)


@assessments_bp.route("/assessments/attempts/<int:attempt_id>/submit", methods=["POST"])
@require_auth()
def submit_attempt_route(attempt_id):
    data = request.get_json(silent=True) if request.is_json else {}
    if not isinstance(data, dict):
        data = {}
    student_id, auth_err = resolve_authorized_student_id(data.get("student_id"))
    if auth_err:
        return auth_err
    try:
        attempt, already_submitted = submit_attempt(
            current_app.config.get("DATABASE_PATH"), attempt_id, student_id, is_admin=_is_admin()
        )
        return jsonify(
            {"status": "success", "already_submitted": already_submitted, "attempt": attempt}
        ), 200
    except AssessmentDomainError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while submitting attempt", 500)


@assessments_bp.route("/assessments/attempts/<int:attempt_id>/result", methods=["GET"])
@require_auth()
def get_attempt_result_route(attempt_id):
    student_id, auth_err = resolve_authorized_student_id(request.args.get("student_id"))
    if auth_err:
        return auth_err
    try:
        result = get_attempt_result(
            current_app.config.get("DATABASE_PATH"), attempt_id, student_id, is_admin=_is_admin()
        )
        return jsonify({"status": "success", "result": result}), 200
    except AssessmentDomainError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while retrieving result", 500)


@assessments_bp.route("/assessments/attempts/<int:attempt_id>/evaluate", methods=["POST"])
@require_admin_or_internal_service()
def evaluate_attempt_route(attempt_id):
    data, body_err = parse_json_body()
    if body_err:
        return body_err
    try:
        res = submit_evaluations(
            current_app.config.get("DATABASE_PATH"),
            attempt_id,
            data.get("evaluations"),
            evaluator_id=data.get("evaluator_id") or _actor_id(),
        )
        return jsonify({"status": "success", "evaluation": res}), 200
    except AssessmentDomainError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while evaluating attempt", 500)


@assessments_bp.route("/assessments/attempts/<int:attempt_id>/publish", methods=["POST"])
@require_auth(roles={"admin"})
def publish_result_route(attempt_id):
    try:
        attempt = publish_attempt_result(current_app.config.get("DATABASE_PATH"), attempt_id)
        return jsonify({"status": "success", "attempt": attempt}), 200
    except AssessmentDomainError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while publishing result", 500)


@assessments_bp.route("/assessments/attempts/<int:attempt_id>/reviews", methods=["POST"])
@require_auth()
def request_review_route(attempt_id):
    data, body_err = parse_json_body()
    if body_err:
        return body_err
    student_id, auth_err = resolve_authorized_student_id(data.get("student_id"))
    if auth_err:
        return auth_err
    try:
        review = request_answer_review(
            current_app.config.get("DATABASE_PATH"), attempt_id, student_id, data
        )
        return jsonify({"status": "success", "review": review}), 201
    except AssessmentDomainError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while requesting review", 500)


@assessments_bp.route("/assessments/reviews/<int:review_id>", methods=["PATCH"])
@require_auth(roles={"admin"})
def resolve_review_route(review_id):
    data, body_err = parse_json_body()
    if body_err:
        return body_err
    try:
        review = resolve_answer_review(
            current_app.config.get("DATABASE_PATH"), review_id, _actor_id(), data
        )
        return jsonify({"status": "success", "review": review}), 200
    except AssessmentDomainError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while resolving review", 500)


@assessments_bp.route("/assessments/<int:assessment_id>/analytics", methods=["GET"])
@require_admin_or_internal_service()
def assessment_analytics_route(assessment_id):
    try:
        analytics = get_assessment_analytics(
            current_app.config.get("DATABASE_PATH"), assessment_id
        )
        return jsonify({"status": "success", "analytics": analytics}), 200
    except AssessmentDomainError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while computing assessment analytics", 500)
