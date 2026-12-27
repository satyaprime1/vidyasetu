"""Centralized request ID and structured observability middleware."""

import logging
import re
import time
import uuid
from flask import g, request

_SAFE_REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_SENSITIVE_CACHE_PREFIXES = ("/api/auth", "/api/students", "/api/insights", "/api/assistant")


def init_observability(application):
    """Configure structured logging, request IDs, and latency tracking."""
    log_level_name = str(application.config.get("LOG_LEVEL", "INFO")).upper()
    log_level = getattr(logging, log_level_name, logging.INFO)
    application.logger.setLevel(log_level)

    @application.before_request
    def _attach_request_context():
        incoming_id = request.headers.get("X-Request-ID", "")
        if _SAFE_REQUEST_ID_RE.match(incoming_id):
            g.request_id = incoming_id
        else:
            g.request_id = uuid.uuid4().hex
        g.request_start_time = time.perf_counter()

    @application.after_request
    def _record_request_metrics(response):
        request_id = getattr(g, "request_id", None) or uuid.uuid4().hex
        start_time = getattr(g, "request_start_time", None)
        duration_ms = (
            round((time.perf_counter() - start_time) * 1000.0, 2)
            if start_time is not None
            else 0.0
        )
        response.headers["X-Request-ID"] = request_id
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        if request.path.startswith(_SENSITIVE_CACHE_PREFIXES):
            response.headers.setdefault("Cache-Control", "no-store")

        application.logger.info(
            "request_id=%s method=%s path=%s status=%s duration_ms=%.2f",
            request_id,
            request.method,
            request.path,
            response.status_code,
            duration_ms,
        )
        return response
