"""Round 8 Adaptive Multimodal Learning Studio API routes."""

import sqlite3
from flask import Blueprint, current_app, g, jsonify, request
from services.authorization import (
    authenticate_request,
    has_valid_internal_service_key,
    is_auth_required,
    require_admin_or_internal_service,
    resolve_authorized_student_id,
)
from services.multimodal_activity_service import (
    list_student_multimodal_activities,
    record_multimodal_activity,
)
from services.multimodal_asset_service import add_package_asset, list_package_assets
from services.multimodal_offline_service import (
    build_package_manifest,
    get_incremental_package_updates,
    verify_package_manifest_checksum,
)
from services.multimodal_package_service import (
    MultimodalError,
    compare_package_versions,
    create_multimodal_package,
    get_multimodal_package,
    get_multimodal_studio_health,
    get_package_versions,
    list_multimodal_packages,
    update_multimodal_package,
)
from services.multimodal_package_validator import (
    list_incomplete_packages,
    validate_package_completeness,
)
from services.validation import error_response, parse_json_body, parse_positive_int

multimodal_bp = Blueprint("multimodal", __name__, url_prefix="/api/v1")


def _authorize_any():
    """Allow valid internal service key or authenticated user."""
    if not is_auth_required():
        return None
    if has_valid_internal_service_key():
        g.auth_service = True
        return None
    _, err_resp = authenticate_request()
    return err_resp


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


def _is_privileged():
    if getattr(g, "auth_service", False):
        return True
    account = getattr(g, "auth_account", None)
    return bool(account and account.get("role") == "admin")


def _current_student_id():
    account = getattr(g, "auth_account", None)
    return account.get("student_id") if account else None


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


@multimodal_bp.route("/multimodal/packages", methods=["POST"])
@require_admin_or_internal_service()
def create_package_route():
    data, body_err = parse_json_body()
    if body_err:
        return body_err
    try:
        pkg = create_multimodal_package(
            current_app.config.get("DATABASE_PATH"), data, created_by=_actor_id()
        )
        return jsonify({"status": "success", "package": pkg}), 201
    except MultimodalError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while creating multimodal package", 500)


@multimodal_bp.route("/multimodal/packages", methods=["GET"])
def list_packages_route():
    auth_err = _authorize_any()
    if auth_err:
        return auth_err
    page, limit, page_err = _parse_pagination()
    if page_err:
        return page_err

    lesson_id = None
    if request.args.get("lesson_id") is not None:
        lesson_id, err = parse_positive_int(request.args.get("lesson_id"), "lesson_id")
        if err:
            return error_response(err, 400)

    try:
        res = list_multimodal_packages(
            current_app.config.get("DATABASE_PATH"),
            lesson_id=lesson_id,
            student_id=_current_student_id(),
            is_admin=_is_privileged(),
            availability_status=request.args.get("availability_status"),
            page=page,
            limit=limit,
        )
        return jsonify({"status": "success", **res}), 200
    except MultimodalError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while listing multimodal packages", 500)


@multimodal_bp.route("/multimodal/packages/<int:package_id>", methods=["GET"])
def get_package_route(package_id):
    auth_err = _authorize_any()
    if auth_err:
        return auth_err
    try:
        pkg = get_multimodal_package(
            current_app.config.get("DATABASE_PATH"),
            package_id,
            student_id=_current_student_id(),
            is_admin=_is_privileged(),
        )
        return jsonify({"status": "success", "package": pkg}), 200
    except MultimodalError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while retrieving multimodal package", 500)


@multimodal_bp.route("/multimodal/packages/<int:package_id>", methods=["PATCH"])
@require_admin_or_internal_service()
def update_package_route(package_id):
    data, body_err = parse_json_body()
    if body_err:
        return body_err
    try:
        pkg = update_multimodal_package(current_app.config.get("DATABASE_PATH"), package_id, data)
        return jsonify({"status": "success", "package": pkg}), 200
    except MultimodalError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while updating multimodal package", 500)


@multimodal_bp.route("/multimodal/packages/<package_code>/versions", methods=["GET"])
def get_package_versions_route(package_code):
    auth_err = _authorize_any()
    if auth_err:
        return auth_err
    try:
        res = get_package_versions(
            current_app.config.get("DATABASE_PATH"),
            package_code,
            student_id=_current_student_id(),
            is_admin=_is_privileged(),
        )
        return jsonify({"status": "success", **res}), 200
    except sqlite3.Error:
        return error_response("Database error while listing package versions", 500)


@multimodal_bp.route("/multimodal/packages/<int:package_id>/assets", methods=["POST"])
@require_admin_or_internal_service()
def add_package_asset_route(package_id):
    data, body_err = parse_json_body()
    if body_err:
        return body_err
    try:
        asset = add_package_asset(current_app.config.get("DATABASE_PATH"), package_id, data)
        return jsonify({"status": "success", "asset": asset}), 201
    except MultimodalError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while adding package asset", 500)


@multimodal_bp.route("/multimodal/packages/<int:package_id>/assets", methods=["GET"])
def list_package_assets_route(package_id):
    auth_err = _authorize_any()
    if auth_err:
        return auth_err
    try:
        res = list_package_assets(
            current_app.config.get("DATABASE_PATH"),
            package_id,
            student_id=_current_student_id(),
            is_admin=_is_privileged(),
        )
        return jsonify({"status": "success", **res}), 200
    except MultimodalError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while listing package assets", 500)


@multimodal_bp.route("/multimodal/packages/<int:package_id>/manifest", methods=["GET"])
def get_package_manifest_route(package_id):
    auth_err = _authorize_any()
    if auth_err:
        return auth_err
    try:
        manifest = build_package_manifest(
            current_app.config.get("DATABASE_PATH"),
            package_id,
            student_id=_current_student_id(),
            is_admin=_is_privileged(),
        )
        return jsonify({"status": "success", "manifest": manifest}), 200
    except MultimodalError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while building package manifest", 500)


@multimodal_bp.route("/multimodal/sync/updates", methods=["GET"])
def incremental_updates_route():
    auth_err = _authorize_any()
    if auth_err:
        return auth_err

    since_id = 0
    if request.args.get("since_id") is not None:
        try:
            since_id = int(request.args.get("since_id"))
        except ValueError:
            return error_response("'since_id' must be a non-negative integer", 400)

    since_version = 0
    if request.args.get("since_version") is not None:
        try:
            since_version = int(request.args.get("since_version"))
        except ValueError:
            return error_response("'since_version' must be a non-negative integer", 400)

    lesson_id = None
    if request.args.get("lesson_id") is not None:
        lesson_id, err = parse_positive_int(request.args.get("lesson_id"), "lesson_id")
        if err:
            return error_response(err, 400)

    try:
        res = get_incremental_package_updates(
            current_app.config.get("DATABASE_PATH"),
            since_id=since_id,
            since_version=since_version,
            lesson_id=lesson_id,
            student_id=_current_student_id(),
            is_admin=_is_privileged(),
        )
        return jsonify({"status": "success", **res}), 200
    except MultimodalError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while retrieving incremental updates", 500)


@multimodal_bp.route("/students/<student_id>/multimodal-activities", methods=["POST"])
def record_multimodal_activity_route(student_id):
    resolved_id, auth_err = _authorize_student_or_internal(student_id)
    if auth_err:
        return auth_err
    data, body_err = parse_json_body()
    if body_err:
        return body_err
    try:
        act, created = record_multimodal_activity(
            current_app.config.get("DATABASE_PATH"), resolved_id, data
        )
        return jsonify(
            {
                "status": "success",
                "created": created,
                "idempotent_replay": not created,
                "activity": act,
            }
        ), (201 if created else 200)
    except MultimodalError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while recording multimodal activity", 500)


@multimodal_bp.route("/students/<student_id>/multimodal-activities", methods=["GET"])
def list_multimodal_activities_route(student_id):
    resolved_id, auth_err = _authorize_student_or_internal(student_id)
    if auth_err:
        return auth_err
    page, limit, page_err = _parse_pagination()
    if page_err:
        return page_err

    lesson_id = None
    if request.args.get("lesson_id") is not None:
        lesson_id, err = parse_positive_int(request.args.get("lesson_id"), "lesson_id")
        if err:
            return error_response(err, 400)

    package_id = None
    if request.args.get("package_id") is not None:
        package_id, err = parse_positive_int(request.args.get("package_id"), "package_id")
        if err:
            return error_response(err, 400)

    try:
        res = list_student_multimodal_activities(
            current_app.config.get("DATABASE_PATH"),
            resolved_id,
            lesson_id=lesson_id,
            package_id=package_id,
            page=page,
            limit=limit,
        )
        return jsonify({"status": "success", **res}), 200
    except sqlite3.Error:
        return error_response("Database error while listing multimodal activities", 500)


@multimodal_bp.route("/multimodal/packages/<package_code>/compare", methods=["GET"])
def compare_package_versions_route(package_code):
    auth_err = _authorize_any()
    if auth_err:
        return auth_err

    from_v, err1 = parse_positive_int(request.args.get("from_version"), "from_version")
    if err1:
        return error_response(err1, 400)
    to_v, err2 = parse_positive_int(request.args.get("to_version"), "to_version")
    if err2:
        return error_response(err2, 400)

    try:
        diff = compare_package_versions(
            current_app.config.get("DATABASE_PATH"),
            package_code,
            from_v,
            to_v,
            student_id=_current_student_id(),
            is_admin=_is_privileged(),
        )
        return jsonify({"status": "success", "comparison": diff}), 200
    except MultimodalError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while comparing package versions", 500)


@multimodal_bp.route("/multimodal/packages/<int:package_id>/manifest/verify", methods=["POST"])
def verify_package_manifest_route(package_id):
    auth_err = _authorize_any()
    if auth_err:
        return auth_err
    data, body_err = parse_json_body()
    if body_err:
        return body_err
    try:
        res = verify_package_manifest_checksum(
            current_app.config.get("DATABASE_PATH"),
            package_id,
            data.get("manifest_checksum"),
            student_id=_current_student_id(),
            is_admin=_is_privileged(),
        )
        return jsonify({"status": "success", **res}), 200
    except MultimodalError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while verifying package manifest", 500)


@multimodal_bp.route("/multimodal/health", methods=["GET"])
@require_admin_or_internal_service()
def multimodal_health_route():
    try:
        health = get_multimodal_studio_health(current_app.config.get("DATABASE_PATH"))
        return jsonify({"status": "success", "multimodal_health": health}), 200
    except sqlite3.Error:
        return error_response("Database error while collecting multimodal health", 500)


@multimodal_bp.route("/multimodal/packages/<int:package_id>/validate", methods=["POST"])
@require_admin_or_internal_service()
def validate_package_completeness_route(package_id):
    data = request.get_json(silent=True) if request.is_json else {}
    if not isinstance(data, dict):
        data = {}
    try:
        report = validate_package_completeness(
            current_app.config.get("DATABASE_PATH"),
            package_id,
            persist_status=bool(data.get("persist_status", False)),
        )
        return jsonify({"status": "success", "validation": report}), 200
    except MultimodalError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.code)
    except sqlite3.Error:
        return error_response("Database error while validating package completeness", 500)


@multimodal_bp.route("/multimodal/packages/incomplete", methods=["GET"])
@require_admin_or_internal_service()
def list_incomplete_packages_route():
    page, limit, page_err = _parse_pagination()
    if page_err:
        return page_err
    try:
        res = list_incomplete_packages(
            current_app.config.get("DATABASE_PATH"), page=page, limit=limit
        )
        return jsonify({"status": "success", **res}), 200
    except sqlite3.Error:
        return error_response("Database error while listing incomplete packages", 500)
