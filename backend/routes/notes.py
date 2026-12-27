"""Student bilingual study notes REST API routes."""

import sqlite3
from flask import Blueprint, current_app, jsonify, request
from database import db_session, db_transaction
from services.authorization import is_auth_required, require_auth, resolve_authorized_student_id
from services.notes_service import (
    create_student_note,
    delete_student_note,
    list_student_notes,
    update_student_note,
)
from services.validation import (
    error_response,
    parse_json_body,
    parse_positive_int,
    require_non_empty_str,
)

notes_bp = Blueprint("notes", __name__, url_prefix="/api")

VALID_NOTE_LANGUAGES = {"en", "te", "bilingual"}
ALLOWED_LIST_PARAMS = {"student_id", "lesson_id", "language", "page", "limit"}


@notes_bp.route("/notes", methods=["GET"])
@require_auth()
def get_notes():
    """List paginated study notes for a student with optional filters."""
    unexpected = set(request.args.keys()) - ALLOWED_LIST_PARAMS
    if unexpected:
        return error_response(
            f"Unsupported query parameter(s): {', '.join(sorted(unexpected))}", 400
        )

    raw_student_id = request.args.get("student_id")
    if raw_student_id is not None:
        if not isinstance(raw_student_id, str) or not raw_student_id.strip():
            return error_response("'student_id' query parameter is required", 400)
        raw_student_id = raw_student_id.strip()
    elif not is_auth_required():
        return error_response("'student_id' query parameter is required", 400)

    student_id, auth_err = resolve_authorized_student_id(raw_student_id)
    if auth_err:
        return auth_err

    lesson_id = None
    if request.args.get("lesson_id") is not None:
        lesson_id, err = parse_positive_int(request.args.get("lesson_id"), "lesson_id")
        if err:
            return error_response(err, 400)

    language = request.args.get("language")
    if language is not None:
        if language.strip() not in VALID_NOTE_LANGUAGES:
            return error_response(
                "'language' must be one of: en, te, bilingual", 400
            )
        language = language.strip()

    page = 1
    if request.args.get("page") is not None:
        page, err = parse_positive_int(request.args.get("page"), "page")
        if err:
            return error_response(err, 400)

    max_limit = int(current_app.config.get("MAX_PAGE_SIZE", 50))
    limit = int(current_app.config.get("DEFAULT_PAGE_SIZE", 10))
    if request.args.get("limit") is not None:
        limit, err = parse_positive_int(request.args.get("limit"), "limit")
        if err:
            return error_response(err, 400)
        if limit > max_limit:
            return error_response(
                f"'limit' cannot exceed maximum page size of {max_limit}", 400
            )

    try:
        with db_session(current_app.config.get("DATABASE_PATH")) as conn:
            result = list_student_notes(
                conn,
                student_id,
                lesson_id=lesson_id,
                language=language,
                page=page,
                limit=limit,
            )
    except sqlite3.Error:
        return error_response("Database error while retrieving notes", 500)

    return jsonify({"status": "success", "student_id": student_id, **result}), 200


@notes_bp.route("/notes", methods=["POST"])
@require_auth()
def create_note():
    """Create a bilingual study note for a student."""
    data, err_resp = parse_json_body()
    if err_resp:
        return err_resp

    raw_student_id = data.get("student_id")
    if raw_student_id is not None:
        raw_student_id, err = require_non_empty_str(data, "student_id")
        if err:
            return error_response(err, 400)
    elif not is_auth_required():
        return error_response("'student_id' must be a non-empty string", 400)

    student_id, auth_err = resolve_authorized_student_id(raw_student_id)
    if auth_err:
        return auth_err

    title, err = require_non_empty_str(data, "title")
    if err:
        return error_response(err, 400)

    body, err = require_non_empty_str(data, "body")
    if err:
        return error_response(err, 400)

    language = data.get("language", "en")
    if not isinstance(language, str) or language.strip() not in VALID_NOTE_LANGUAGES:
        return error_response("'language' must be one of: en, te, bilingual", 400)
    language = language.strip()

    lesson_id = None
    if data.get("lesson_id") is not None:
        lesson_id, err = parse_positive_int(data.get("lesson_id"), "lesson_id")
        if err:
            return error_response(err, 400)

    sync_event_id = data.get("sync_event_id")
    if sync_event_id is not None:
        if not isinstance(sync_event_id, str) or not sync_event_id.strip():
            return error_response("'sync_event_id' must be a non-empty string", 400)
        sync_event_id = sync_event_id.strip()

    try:
        with db_transaction(current_app.config.get("DATABASE_PATH"), immediate=True) as conn:
            note, outcome, err_msg = create_student_note(
                conn,
                student_id=student_id,
                title=title,
                body=body,
                language=language,
                lesson_id=lesson_id,
                sync_event_id=sync_event_id,
            )
    except sqlite3.Error:
        return error_response("Database error while creating note", 500)

    if outcome == "not_found":
        return error_response(err_msg, 404)
    if outcome == "conflict":
        return error_response(err_msg, 409)

    status_code = 200 if outcome == "duplicate" else 201
    return (
        jsonify(
            {
                "status": "success",
                "duplicate_submission": outcome == "duplicate",
                "note": note,
            }
        ),
        status_code,
    )


@notes_bp.route("/notes/<note_id>", methods=["PUT", "PATCH"])
@require_auth()
def update_note(note_id):
    """Update an existing study note owned by student_id."""
    parsed_id, err = parse_positive_int(note_id, "note_id")
    if err:
        return error_response(err, 400)

    data, err_resp = parse_json_body()
    if err_resp:
        return err_resp

    raw_student_id = data.get("student_id")
    if raw_student_id is not None:
        raw_student_id, err = require_non_empty_str(data, "student_id")
        if err:
            return error_response(err, 400)
    elif not is_auth_required():
        return error_response("'student_id' must be a non-empty string", 400)

    student_id, auth_err = resolve_authorized_student_id(raw_student_id)
    if auth_err:
        return auth_err

    updates = {}
    if "title" in data:
        title, err = require_non_empty_str(data, "title")
        if err:
            return error_response(err, 400)
        updates["title"] = title

    if "body" in data:
        body, err = require_non_empty_str(data, "body")
        if err:
            return error_response(err, 400)
        updates["body"] = body

    if "language" in data:
        lang = data.get("language")
        if not isinstance(lang, str) or lang.strip() not in VALID_NOTE_LANGUAGES:
            return error_response("'language' must be one of: en, te, bilingual", 400)
        updates["language"] = lang.strip()

    if "lesson_id" in data:
        if data["lesson_id"] is None:
            updates["lesson_id"] = None
        else:
            lid, err = parse_positive_int(data["lesson_id"], "lesson_id")
            if err:
                return error_response(err, 400)
            updates["lesson_id"] = lid

    if not updates:
        return error_response("At least one updatable field is required", 400)

    try:
        with db_transaction(current_app.config.get("DATABASE_PATH"), immediate=True) as conn:
            note, outcome, err_msg = update_student_note(
                conn, parsed_id, student_id, updates
            )
    except sqlite3.Error:
        return error_response("Database error while updating note", 500)

    if outcome == "not_found":
        return error_response(err_msg, 404)
    if outcome == "forbidden":
        return error_response(err_msg, 403)

    return jsonify({"status": "success", "note": note}), 200


@notes_bp.route("/notes/<note_id>", methods=["DELETE"])
@require_auth()
def remove_note(note_id):
    """Delete a study note owned by student_id."""
    parsed_id, err = parse_positive_int(note_id, "note_id")
    if err:
        return error_response(err, 400)

    raw_student_id = request.args.get("student_id")
    if raw_student_id is not None:
        if not isinstance(raw_student_id, str) or not raw_student_id.strip():
            return error_response("'student_id' query parameter is required", 400)
        raw_student_id = raw_student_id.strip()
    elif not is_auth_required():
        return error_response("'student_id' query parameter is required", 400)

    student_id, auth_err = resolve_authorized_student_id(raw_student_id)
    if auth_err:
        return auth_err

    try:
        with db_transaction(current_app.config.get("DATABASE_PATH"), immediate=True) as conn:
            outcome, err_msg = delete_student_note(conn, parsed_id, student_id)
    except sqlite3.Error:
        return error_response("Database error while deleting note", 500)

    if outcome == "not_found":
        return error_response(err_msg, 404)
    if outcome == "forbidden":
        return error_response(err_msg, 403)

    return jsonify({"status": "success", "deleted_note_id": parsed_id}), 200
