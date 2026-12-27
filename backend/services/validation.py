"""Reusable request validation and error-response helpers."""

from datetime import datetime
from flask import g, has_request_context, jsonify, request


DEFAULT_ERROR_CODES = {
    400: "bad_request",
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    409: "conflict",
    413: "payload_too_large",
    429: "rate_limited",
    500: "internal_error",
    502: "bad_gateway",
    503: "service_unavailable",
    504: "gateway_timeout",
}


def error_response(message, status_code, details=None, error_code=None):
    """Build a consistent JSON error response including error_code and request_id."""
    resolved_code = error_code
    if not resolved_code and isinstance(details, dict) and isinstance(details.get("code"), str):
        resolved_code = details["code"]
    if not resolved_code:
        resolved_code = DEFAULT_ERROR_CODES.get(status_code, "error")

    payload = {
        "status": "error",
        "error_code": resolved_code,
        "message": message,
    }
    if has_request_context() and getattr(g, "request_id", None):
        payload["request_id"] = g.request_id
    if details is not None:
        payload["details"] = details
    return jsonify(payload), status_code


def parse_json_body():
    """Parse a JSON object body from the current Flask request."""
    if not request.is_json:
        return None, error_response("Request Content-Type must be application/json", 400)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None, error_response("Request body must be a valid JSON object", 400)
    return data, None


def require_non_empty_str(data, field_name):
    """Validate that a required field is a non-empty string."""
    value = data.get(field_name)
    if not isinstance(value, str) or not value.strip():
        return None, f"'{field_name}' must be a non-empty string"
    return value.strip(), None


def parse_positive_int(value, field_name):
    """Validate that a value is a positive integer (rejecting booleans)."""
    if isinstance(value, bool):
        return None, f"'{field_name}' must be a positive integer"
    if isinstance(value, int):
        parsed = value
    elif isinstance(value, str) and value.strip().isdigit():
        parsed = int(value.strip())
    else:
        return None, f"'{field_name}' must be a positive integer"

    if parsed <= 0:
        return None, f"'{field_name}' must be a positive integer"
    return parsed, None


def is_valid_iso_timestamp(value):
    """Return True if value is a valid non-empty ISO-8601 timestamp string."""
    if not isinstance(value, str) or not value.strip():
        return False
    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    try:
        datetime.fromisoformat(normalized)
        return True
    except ValueError:
        return False
