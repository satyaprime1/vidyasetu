"""Offline lesson content versioning and incremental sync routes."""

import sqlite3
from flask import Blueprint, current_app, jsonify, request
from database import get_db_connection
from services.lesson_sync import build_incremental_changes, build_sync_manifest
from services.validation import error_response, parse_positive_int

lesson_sync_bp = Blueprint("lesson_sync", __name__, url_prefix="/api")

ALLOWED_CHANGES_PARAMS = {"since_version", "limit"}


def _parse_non_negative_int(raw_value, field_name):
    """Validate that raw_value represents an integer >= 0."""
    if isinstance(raw_value, bool) or not isinstance(raw_value, str):
        return None, f"'{field_name}' must be a non-negative integer"
    stripped = raw_value.strip()
    if not stripped.isdigit():
        return None, f"'{field_name}' must be a non-negative integer"
    return int(stripped), None


@lesson_sync_bp.route("/sync/lessons/manifest", methods=["GET"])
def get_lessons_sync_manifest():
    """Return the current lesson synchronization manifest."""
    try:
        conn = get_db_connection(current_app.config.get("DATABASE_PATH"))
        try:
            manifest = build_sync_manifest(conn)
        finally:
            conn.close()
    except sqlite3.Error:
        return error_response(
            "Unable to retrieve lesson synchronization manifest", 500
        )

    return jsonify(manifest), 200


@lesson_sync_bp.route("/sync/lessons/changes", methods=["GET"])
def get_lessons_sync_changes():
    """Return paginated incremental lesson changes after since_version."""
    unexpected = set(request.args.keys()) - ALLOWED_CHANGES_PARAMS
    if unexpected:
        return error_response(
            f"Unsupported query parameter(s): {', '.join(sorted(unexpected))}",
            400,
        )

    raw_since = request.args.get("since_version")
    if raw_since is None:
        since_version = 0
    else:
        since_version, err = _parse_non_negative_int(raw_since, "since_version")
        if err:
            return error_response(err, 400)

    default_limit = int(current_app.config.get("DEFAULT_LESSON_SYNC_LIMIT", 100))
    max_limit = int(current_app.config.get("MAX_LESSON_SYNC_LIMIT", 500))

    raw_limit = request.args.get("limit")
    if raw_limit is None:
        limit = default_limit
    else:
        limit, err = parse_positive_int(raw_limit, "limit")
        if err:
            return error_response(err, 400)
        if limit > max_limit:
            return error_response(
                f"'limit' cannot exceed maximum batch size of {max_limit}",
                400,
            )

    try:
        conn = get_db_connection(current_app.config.get("DATABASE_PATH"))
        try:
            payload = build_incremental_changes(conn, since_version, limit)
        finally:
            conn.close()
    except sqlite3.Error:
        return error_response(
            "Unable to retrieve incremental lesson changes", 500
        )

    return jsonify(payload), 200
