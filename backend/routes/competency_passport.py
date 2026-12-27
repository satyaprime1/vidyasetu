"""Round 11 Unified Evidence, Competency Intelligence, Skill Passport & AI Data Contracts."""

from __future__ import annotations

from functools import wraps
from typing import Any, Callable

from flask import Blueprint, g, jsonify, request

from services.authorization import (
    has_valid_internal_service_key,
    require_auth,
    resolve_authorized_student_id,
)
from services.competency_passport_service import (
    CompetencyPassportError,
    get_curriculum_intelligence_context,
    get_learning_pattern_evidence,
    get_student_skill_passport,
    list_competency_evidence,
    record_competency_evidence,
    upsert_skill_passport_entry,
)
from services.learner_evidence_service import LearnerEvidenceError
from services.unified_evidence_service import (
    list_all_evidence_sources,
    query_unified_learning_evidence,
)
from services.validation import error_response, parse_json_body, parse_positive_int

competency_passport_bp = Blueprint("competency_passport", __name__)


def _require_student_or_internal(fn: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        if has_valid_internal_service_key():
            return fn(*args, **kwargs)
        return require_auth(roles={"student", "admin"})(fn)(*args, **kwargs)

    return wrapper


def _authorized_student_scope(requested_student_id: str) -> tuple[str | None, Any]:
    if has_valid_internal_service_key():
        return requested_student_id, None
    return resolve_authorized_student_id(requested_student_id)


def _is_authorised_verifier() -> bool:
    if has_valid_internal_service_key():
        return True
    auth_account = getattr(g, "auth_account", None)
    return bool(auth_account and auth_account.get("role") == "admin")


@competency_passport_bp.get("/api/v1/unified-evidence/sources")
@_require_student_or_internal
def list_unified_evidence_sources_route():
    sources = list_all_evidence_sources()
    return jsonify({"status": "success", "sources": sources, "count": len(sources)}), 200


@competency_passport_bp.get("/api/v1/students/<student_id>/unified-evidence")
@_require_student_or_internal
def get_unified_evidence_route(student_id: str):
    authorized_id, auth_err = _authorized_student_scope(student_id)
    if auth_err is not None:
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

    lesson_id = None
    if request.args.get("lesson_id") is not None:
        lesson_id, err = parse_positive_int(request.args.get("lesson_id"), "lesson_id")
        if err:
            return error_response(err, 400)

    try:
        res = query_unified_learning_evidence(
            authorized_id or student_id,
            page=page,
            limit=limit,
            evidence_type=request.args.get("evidence_type"),
            source_table=request.args.get("source_table"),
            verification_status=request.args.get("verification_status"),
            lesson_id=lesson_id,
            subject=request.args.get("subject"),
            topic=request.args.get("topic"),
            start_date=request.args.get("start_date"),
            end_date=request.args.get("end_date"),
            sort_order=request.args.get("sort_order", "desc"),
        )
        return jsonify({"status": "success", **res}), 200
    except LearnerEvidenceError as exc:
        return error_response(exc.message, exc.status_code)


@competency_passport_bp.post("/api/v1/students/<student_id>/competencies/evidence")
@_require_student_or_internal
def record_competency_evidence_route(student_id: str):
    authorized_id, auth_err = _authorized_student_scope(student_id)
    if auth_err is not None:
        return auth_err
    payload, parse_err = parse_json_body()
    if parse_err is not None:
        return parse_err
    try:
        record, replayed = record_competency_evidence(authorized_id or student_id, payload)
        return (
            jsonify(
                {
                    "status": "success",
                    "competency_evidence": record,
                    "idempotent_replay": replayed,
                }
            ),
            200 if replayed else 201,
        )
    except CompetencyPassportError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.error_code)


@competency_passport_bp.get("/api/v1/students/<student_id>/competencies/evidence")
@_require_student_or_internal
def list_competency_evidence_route(student_id: str):
    authorized_id, auth_err = _authorized_student_scope(student_id)
    if auth_err is not None:
        return auth_err
    try:
        items = list_competency_evidence(
            authorized_id or student_id,
            competency_code=request.args.get("competency_code"),
            verification_status=request.args.get("verification_status"),
        )
        return jsonify({"status": "success", "competency_evidence": items, "count": len(items)}), 200
    except CompetencyPassportError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.error_code)


@competency_passport_bp.get("/api/v1/students/<student_id>/skill-passport")
@_require_student_or_internal
def get_skill_passport_route(student_id: str):
    authorized_id, auth_err = _authorized_student_scope(student_id)
    if auth_err is not None:
        return auth_err
    passport = get_student_skill_passport(authorized_id or student_id)
    return jsonify({"status": "success", "skill_passport": passport}), 200


@competency_passport_bp.post("/api/v1/students/<student_id>/skill-passport")
@_require_student_or_internal
def upsert_skill_passport_entry_route(student_id: str):
    authorized_id, auth_err = _authorized_student_scope(student_id)
    if auth_err is not None:
        return auth_err
    payload, parse_err = parse_json_body()
    if parse_err is not None:
        return parse_err
    actor_id = (
        "internal_service"
        if has_valid_internal_service_key()
        else (getattr(g, "auth_account", {}) or {}).get("student_id") or "student"
    )
    try:
        entry = upsert_skill_passport_entry(
            authorized_id or student_id,
            payload,
            actor_id=actor_id,
            is_authorised_verifier=_is_authorised_verifier(),
        )
        return jsonify({"status": "success", "entry": entry}), 200
    except CompetencyPassportError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.error_code)


@competency_passport_bp.get("/api/v1/students/<student_id>/curriculum-evidence")
@_require_student_or_internal
def get_curriculum_evidence_route(student_id: str):
    authorized_id, auth_err = _authorized_student_scope(student_id)
    if auth_err is not None:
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
    data = get_curriculum_intelligence_context(
        authorized_id or student_id,
        subject=request.args.get("subject"),
        grade=request.args.get("grade"),
        page=page,
        limit=min(limit, 100),
    )
    return jsonify({"status": "success", **data}), 200


@competency_passport_bp.get("/api/v1/students/<student_id>/learning-patterns/evidence")
@_require_student_or_internal
def get_learning_pattern_evidence_route(student_id: str):
    authorized_id, auth_err = _authorized_student_scope(student_id)
    if auth_err is not None:
        return auth_err
    page = 1
    if request.args.get("page") is not None:
        page, err = parse_positive_int(request.args.get("page"), "page")
        if err:
            return error_response(err, 400)
    limit = 50
    if request.args.get("limit") is not None:
        limit, err = parse_positive_int(request.args.get("limit"), "limit")
        if err:
            return error_response(err, 400)
    try:
        data = get_learning_pattern_evidence(
            authorized_id or student_id,
            page=page,
            limit=min(limit, 100),
            start_date=request.args.get("start_date"),
            end_date=request.args.get("end_date"),
            subject=request.args.get("subject"),
        )
        return jsonify({"status": "success", **data}), 200
    except LearnerEvidenceError as exc:
        return error_response(exc.message, exc.status_code)
