"""Authenticated student-scoped data portability routes."""

import sqlite3
from flask import Blueprint, current_app, g, jsonify
from services.authorization import require_auth
from services.student_data_export import (
    ExportSizeLimitError,
    export_student_portability_package,
)
from services.student_data_import import (
    DuplicatePortabilityPackageError,
    PortabilityValidationError,
    import_student_portability_package,
    preview_student_import,
)
from services.validation import error_response, parse_json_body

students_bp = Blueprint("students", __name__, url_prefix="/api/students")


@students_bp.route("/me/export", methods=["GET"])
@require_auth()
def export_my_data():
    """Export portability package strictly for the authenticated student."""
    account = getattr(g, "auth_account", None)
    db_path = current_app.config.get("DATABASE_PATH")
    try:
        package = export_student_portability_package(db_path, account["student_id"])
    except ExportSizeLimitError as exc:
        return error_response(str(exc), 413)
    except ValueError as exc:
        return error_response(str(exc), 400)
    except sqlite3.Error:
        return error_response("Database error while exporting student data", 500)

    return jsonify({"status": "success", "package": package}), 200


@students_bp.route("/me/import/preview", methods=["POST"])
@require_auth()
def preview_my_import():
    """Dry-run portability import preview scoped to the authenticated student."""
    account = getattr(g, "auth_account", None)
    data, err_resp = parse_json_body()
    if err_resp:
        return err_resp
    package = data.get("package", data)
    db_path = current_app.config.get("DATABASE_PATH")

    try:
        preview = preview_student_import(
            db_path, package, target_student_id=account["student_id"]
        )
    except DuplicatePortabilityPackageError as exc:
        return error_response(str(exc), 409)
    except PortabilityValidationError as exc:
        msg = str(exc)
        code = 403 if "cross-student" in msg.lower() else 400
        return error_response(msg, code)
    except sqlite3.Error:
        return error_response("Database error while previewing student import", 500)

    return jsonify({"status": "success", "preview": preview}), 200


@students_bp.route("/me/import", methods=["POST"])
@require_auth()
def import_my_data():
    """Atomically import a verified portability package for the authenticated student."""
    account = getattr(g, "auth_account", None)
    data, err_resp = parse_json_body()
    if err_resp:
        return err_resp
    package = data.get("package", data)
    db_path = current_app.config.get("DATABASE_PATH")

    try:
        result = import_student_portability_package(
            db_path,
            package,
            target_student_id=account["student_id"],
            apply=True,
        )
    except DuplicatePortabilityPackageError as exc:
        return error_response(str(exc), 409)
    except PortabilityValidationError as exc:
        msg = str(exc)
        code = 403 if "cross-student" in msg.lower() else 400
        return error_response(msg, code)
    except sqlite3.Error:
        return error_response("Database error while importing student data", 500)

    return jsonify({"status": "success", "result": result}), 200
