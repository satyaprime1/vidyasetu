"""Round 11 Collaborative Learning, Peer Teaching & Socratic Discussion REST APIs."""

from __future__ import annotations

from functools import wraps
from typing import Any, Callable

from flask import Blueprint, g, jsonify

from services.authorization import (
    has_valid_internal_service_key,
    require_admin_or_internal_service,
    require_auth,
)
from services.collaboration_service import (
    CollaborationError,
    add_discussion_participant,
    add_group_member,
    close_socratic_discussion,
    create_learning_group,
    create_peer_teaching_session,
    create_socratic_discussion,
    get_group_activity_summary,
    get_group_detail,
    get_group_history,
    list_discussion_messages,
    list_peer_teaching_sessions,
    list_student_groups,
    moderate_discussion_message,
    post_discussion_message,
    remove_group_member,
    update_group_member_role,
    update_group_status,
    update_peer_teaching_session,
)
from services.validation import error_response, parse_json_body

collaboration_bp = Blueprint("collaboration", __name__)


def _require_student_or_internal(fn: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        if has_valid_internal_service_key():
            return fn(*args, **kwargs)
        return require_auth(roles={"student", "admin"})(fn)(*args, **kwargs)

    return wrapper


def _actor_context() -> tuple[str, bool]:
    if has_valid_internal_service_key():
        return "internal_service", True
    auth_account = getattr(g, "auth_account", None) or {}
    is_admin = auth_account.get("role") == "admin"
    actor_id = auth_account.get("student_id") or auth_account.get("username") or "admin"
    return str(actor_id), is_admin


@collaboration_bp.post("/api/v1/learning-groups")
@_require_student_or_internal
def create_learning_group_route():
    actor_id, _ = _actor_context()
    payload, parse_err = parse_json_body()
    if parse_err is not None:
        return parse_err
    owner_id = payload.get("owner_student_id") or actor_id
    try:
        group = create_learning_group(str(owner_id), payload)
        return jsonify({"status": "success", "group": group}), 201
    except CollaborationError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.error_code)


@collaboration_bp.get("/api/v1/learning-groups")
@_require_student_or_internal
def list_learning_groups_route():
    actor_id, is_admin_or_internal = _actor_context()
    groups = list_student_groups(
        "" if is_admin_or_internal else actor_id,
        is_admin_or_internal=is_admin_or_internal,
    )
    return jsonify({"status": "success", "groups": groups, "count": len(groups)}), 200


@collaboration_bp.get("/api/v1/learning-groups/<int:group_id>")
@_require_student_or_internal
def get_learning_group_route(group_id: int):
    actor_id, is_admin_or_internal = _actor_context()
    try:
        group = get_group_detail(group_id, actor_id, is_admin_or_internal=is_admin_or_internal)
        return jsonify({"status": "success", "group": group}), 200
    except CollaborationError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.error_code)


@collaboration_bp.post("/api/v1/learning-groups/<int:group_id>/members")
@_require_student_or_internal
def add_group_member_route(group_id: int):
    actor_id, is_admin_or_internal = _actor_context()
    payload, parse_err = parse_json_body()
    if parse_err is not None:
        return parse_err
    try:
        member = add_group_member(
            group_id,
            actor_id,
            payload,
            is_admin_or_internal=is_admin_or_internal,
        )
        return jsonify({"status": "success", "member": member}), 201
    except CollaborationError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.error_code)


@collaboration_bp.delete("/api/v1/learning-groups/<int:group_id>/members/<target_student_id>")
@_require_student_or_internal
def remove_group_member_route(group_id: int, target_student_id: str):
    actor_id, is_admin_or_internal = _actor_context()
    try:
        result = remove_group_member(
            group_id,
            target_student_id,
            actor_id,
            is_admin_or_internal=is_admin_or_internal,
        )
        return jsonify({"status": "success", "membership": result}), 200
    except CollaborationError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.error_code)


@collaboration_bp.patch("/api/v1/learning-groups/<int:group_id>/members/<target_student_id>/role")
@_require_student_or_internal
def update_group_member_role_route(group_id: int, target_student_id: str):
    actor_id, is_admin_or_internal = _actor_context()
    payload, parse_err = parse_json_body()
    if parse_err is not None:
        return parse_err
    try:
        member = update_group_member_role(
            group_id,
            target_student_id,
            actor_id,
            str(payload.get("role", "")),
            is_admin_or_internal=is_admin_or_internal,
        )
        return jsonify({"status": "success", "member": member}), 200
    except CollaborationError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.error_code)


@collaboration_bp.get("/api/v1/learning-groups/<int:group_id>/history")
@_require_student_or_internal
def get_group_history_route(group_id: int):
    actor_id, is_admin_or_internal = _actor_context()
    try:
        history = get_group_history(group_id, actor_id, is_admin_or_internal=is_admin_or_internal)
        return jsonify({"status": "success", "history": history, "count": len(history)}), 200
    except CollaborationError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.error_code)


@collaboration_bp.post("/api/v1/peer-teaching/sessions")
@_require_student_or_internal
def create_peer_teaching_session_route():
    actor_id, _ = _actor_context()
    payload, parse_err = parse_json_body()
    if parse_err is not None:
        return parse_err
    try:
        session, replayed = create_peer_teaching_session(actor_id, payload)
        return (
            jsonify({"status": "success", "session": session, "idempotent_replay": replayed}),
            200 if replayed else 201,
        )
    except CollaborationError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.error_code)


@collaboration_bp.get("/api/v1/peer-teaching/sessions")
@_require_student_or_internal
def list_peer_teaching_sessions_route():
    actor_id, _ = _actor_context()
    sessions = list_peer_teaching_sessions(actor_id)
    return jsonify({"status": "success", "sessions": sessions, "count": len(sessions)}), 200


@collaboration_bp.patch("/api/v1/peer-teaching/sessions/<int:session_id>")
@_require_student_or_internal
def update_peer_teaching_session_route(session_id: int):
    actor_id, is_admin_or_internal = _actor_context()
    payload, parse_err = parse_json_body()
    if parse_err is not None:
        return parse_err
    try:
        session = update_peer_teaching_session(
            session_id,
            actor_id,
            payload,
            is_admin_or_internal=is_admin_or_internal,
        )
        return jsonify({"status": "success", "session": session}), 200
    except CollaborationError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.error_code)


@collaboration_bp.post("/api/v1/socratic-discussions")
@_require_student_or_internal
def create_socratic_discussion_route():
    actor_id, _ = _actor_context()
    payload, parse_err = parse_json_body()
    if parse_err is not None:
        return parse_err
    try:
        discussion = create_socratic_discussion(actor_id, payload)
        return jsonify({"status": "success", "discussion": discussion}), 201
    except CollaborationError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.error_code)


@collaboration_bp.get("/api/v1/socratic-discussions/<int:discussion_id>/messages")
@_require_student_or_internal
def list_discussion_messages_route(discussion_id: int):
    actor_id, is_admin_or_internal = _actor_context()
    try:
        data = list_discussion_messages(
            discussion_id,
            actor_id,
            is_admin_or_internal=is_admin_or_internal,
        )
        return jsonify({"status": "success", **data}), 200
    except CollaborationError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.error_code)


@collaboration_bp.post("/api/v1/socratic-discussions/<int:discussion_id>/messages")
@_require_student_or_internal
def post_discussion_message_route(discussion_id: int):
    actor_id, is_admin_or_internal = _actor_context()
    payload, parse_err = parse_json_body()
    if parse_err is not None:
        return parse_err
    try:
        msg, replayed = post_discussion_message(
            discussion_id,
            actor_id,
            payload,
            is_admin_or_internal=is_admin_or_internal,
        )
        return (
            jsonify({"status": "success", "message": msg, "idempotent_replay": replayed}),
            200 if replayed else 201,
        )
    except CollaborationError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.error_code)


@collaboration_bp.patch("/api/v1/socratic-discussions/messages/<int:message_id>/moderation")
@require_admin_or_internal_service()
def moderate_discussion_message_route(message_id: int):
    payload, parse_err = parse_json_body()
    if parse_err is not None:
        return parse_err
    try:
        msg = moderate_discussion_message(
            message_id,
            str(payload.get("moderation_status", "")),
            reason=payload.get("reason"),
        )
        return jsonify({"status": "success", "message": msg}), 200
    except CollaborationError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.error_code)


@collaboration_bp.post("/api/v1/socratic-discussions/<int:discussion_id>/close")
@_require_student_or_internal
def close_socratic_discussion_route(discussion_id: int):
    actor_id, is_admin_or_internal = _actor_context()
    try:
        discussion = close_socratic_discussion(
            discussion_id,
            actor_id,
            is_admin_or_internal=is_admin_or_internal,
        )
        return jsonify({"status": "success", "discussion": discussion}), 200
    except CollaborationError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.error_code)


@collaboration_bp.patch("/api/v1/learning-groups/<int:group_id>/status")
@_require_student_or_internal
def update_group_status_route(group_id: int):
    actor_id, is_admin_or_internal = _actor_context()
    payload, parse_err = parse_json_body()
    if parse_err is not None:
        return parse_err
    try:
        group = update_group_status(
            group_id,
            actor_id,
            str(payload.get("status", "")),
            is_admin_or_internal=is_admin_or_internal,
        )
        return jsonify({"status": "success", "group": group}), 200
    except CollaborationError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.error_code)


@collaboration_bp.get("/api/v1/learning-groups/<int:group_id>/activity-summary")
@_require_student_or_internal
def get_group_activity_summary_route(group_id: int):
    actor_id, is_admin_or_internal = _actor_context()
    try:
        summary = get_group_activity_summary(
            group_id,
            actor_id,
            is_admin_or_internal=is_admin_or_internal,
        )
        return jsonify({"status": "success", "summary": summary}), 200
    except CollaborationError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.error_code)


@collaboration_bp.post("/api/v1/socratic-discussions/<int:discussion_id>/participants")
@_require_student_or_internal
def add_discussion_participant_route(discussion_id: int):
    actor_id, is_admin_or_internal = _actor_context()
    payload, parse_err = parse_json_body()
    if parse_err is not None:
        return parse_err
    try:
        participant = add_discussion_participant(
            discussion_id,
            actor_id,
            payload.get("student_id", ""),
            role=payload.get("role", "participant"),
            is_admin_or_internal=is_admin_or_internal,
        )
        return jsonify({"status": "success", "participant": participant}), 201
    except CollaborationError as exc:
        return error_response(exc.message, exc.status_code, error_code=exc.error_code)
