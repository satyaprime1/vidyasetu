"""Round 10 Unified Learning Journey Management REST API Blueprint."""

from __future__ import annotations

from functools import wraps
from typing import Any, Callable

from flask import Blueprint, jsonify, request

from services.ai_decision_intervention_service import (
    create_learning_intervention,
    get_orchestrator_learner_state,
    list_student_ai_decisions,
    list_student_interventions,
    record_ai_decision,
    update_learning_intervention,
)
from services.authorization import (
    has_valid_internal_service_key,
    require_auth,
    resolve_authorized_student_id,
)
from services.learning_journey_service import (
    JourneyServiceError,
    add_journey_activity,
    complete_journey_activity,
    create_learning_goal,
    create_learning_journey,
    get_journey_detail,
    get_journey_history,
    list_journey_activities,
    list_student_journeys,
    list_student_learning_goals,
    skip_journey_activity,
    start_journey_activity,
    transition_journey_status,
    update_journey,
    update_learning_goal,
)
from services.validation import error_response, parse_json_body

learning_journeys_bp = Blueprint("learning_journeys", __name__)


def _require_student_or_internal(fn: Callable[..., Any]) -> Callable[..., Any]:
    """Allow authenticated students/admins or Satya's internal AI orchestrator."""

    @wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        if has_valid_internal_service_key():
            return fn(*args, **kwargs)
        return require_auth(roles={"student", "admin"})(fn)(*args, **kwargs)

    return wrapper


def _authorized_student_scope(requested_student_id: str | None = None) -> tuple[str | None, Any]:
    if has_valid_internal_service_key():
        return requested_student_id, None
    return resolve_authorized_student_id(requested_student_id)


def _handle_service_error(exc: JourneyServiceError):
    return error_response(
        exc.message,
        exc.status_code,
        details=exc.details,
        error_code=exc.error_code,
    )


def _optional_json_body() -> tuple[dict[str, Any], Any]:
    if not request.data or not request.data.strip():
        return {}, None
    return parse_json_body()


# ---------------------------------------------------------------------------
# Multi-Goal Management
# ---------------------------------------------------------------------------


@learning_journeys_bp.post("/api/v1/students/<student_id>/learning-goals")
@_require_student_or_internal
def create_student_goal_route(student_id: str):
    authorized_id, auth_err = _authorized_student_scope(student_id)
    if auth_err is not None:
        return auth_err
    payload, parse_err = parse_json_body()
    if parse_err is not None:
        return parse_err
    try:
        goal = create_learning_goal(authorized_id or student_id, payload)
        return jsonify({"status": "success", "goal": goal}), 201
    except JourneyServiceError as exc:
        return _handle_service_error(exc)


@learning_journeys_bp.get("/api/v1/students/<student_id>/learning-goals")
@_require_student_or_internal
def list_student_goals_route(student_id: str):
    authorized_id, auth_err = _authorized_student_scope(student_id)
    if auth_err is not None:
        return auth_err
    status_filter = request.args.get("status")
    try:
        goals = list_student_learning_goals(authorized_id or student_id, status=status_filter)
        return jsonify({"status": "success", "goals": goals, "count": len(goals)}), 200
    except JourneyServiceError as exc:
        return _handle_service_error(exc)


@learning_journeys_bp.patch("/api/v1/learning-goals/<int:goal_id>")
@_require_student_or_internal
def update_goal_route(goal_id: int):
    authorized_id, auth_err = _authorized_student_scope(None)
    if auth_err is not None:
        return auth_err
    payload, parse_err = parse_json_body()
    if parse_err is not None:
        return parse_err
    try:
        goal = update_learning_goal(goal_id, payload, student_id=authorized_id)
        return jsonify({"status": "success", "goal": goal}), 200
    except JourneyServiceError as exc:
        return _handle_service_error(exc)


# ---------------------------------------------------------------------------
# Learning Journeys & Lifecycle
# ---------------------------------------------------------------------------


@learning_journeys_bp.post("/api/v1/students/<student_id>/journeys")
@_require_student_or_internal
def create_journey_route(student_id: str):
    authorized_id, auth_err = _authorized_student_scope(student_id)
    if auth_err is not None:
        return auth_err
    payload, parse_err = parse_json_body()
    if parse_err is not None:
        return parse_err
    actor_type = "ai_orchestrator" if has_valid_internal_service_key() else "student"
    try:
        journey, replayed = create_learning_journey(
            authorized_id or student_id,
            payload,
            actor_type=actor_type,
        )
        return (
            jsonify(
                {
                    "status": "success",
                    "journey": journey,
                    "idempotent_replay": replayed,
                }
            ),
            200 if replayed else 201,
        )
    except JourneyServiceError as exc:
        return _handle_service_error(exc)


@learning_journeys_bp.get("/api/v1/students/<student_id>/journeys")
@_require_student_or_internal
def list_journeys_route(student_id: str):
    authorized_id, auth_err = _authorized_student_scope(student_id)
    if auth_err is not None:
        return auth_err
    status_filter = request.args.get("status")
    goal_id_raw = request.args.get("goal_id")
    goal_id = None
    if goal_id_raw is not None:
        try:
            goal_id = int(goal_id_raw)
        except ValueError:
            return error_response("Query parameter 'goal_id' must be an integer.", 400)
    try:
        journeys = list_student_journeys(
            authorized_id or student_id,
            status=status_filter,
            goal_id=goal_id,
        )
        return jsonify({"status": "success", "journeys": journeys, "count": len(journeys)}), 200
    except JourneyServiceError as exc:
        return _handle_service_error(exc)


@learning_journeys_bp.get("/api/v1/journeys/<int:journey_id>")
@_require_student_or_internal
def get_journey_route(journey_id: int):
    authorized_id, auth_err = _authorized_student_scope(None)
    if auth_err is not None:
        return auth_err
    try:
        journey = get_journey_detail(journey_id, student_id=authorized_id)
        return jsonify({"status": "success", "journey": journey}), 200
    except JourneyServiceError as exc:
        return _handle_service_error(exc)


@learning_journeys_bp.patch("/api/v1/journeys/<int:journey_id>")
@_require_student_or_internal
def update_journey_route(journey_id: int):
    authorized_id, auth_err = _authorized_student_scope(None)
    if auth_err is not None:
        return auth_err
    payload, parse_err = parse_json_body()
    if parse_err is not None:
        return parse_err
    actor_type = "ai_orchestrator" if has_valid_internal_service_key() else "student"
    try:
        journey = update_journey(journey_id, payload, student_id=authorized_id, actor_type=actor_type)
        return jsonify({"status": "success", "journey": journey}), 200
    except JourneyServiceError as exc:
        return _handle_service_error(exc)


@learning_journeys_bp.post("/api/v1/journeys/<int:journey_id>/pause")
@_require_student_or_internal
def pause_journey_route(journey_id: int):
    authorized_id, auth_err = _authorized_student_scope(None)
    if auth_err is not None:
        return auth_err
    payload, parse_err = _optional_json_body()
    if parse_err is not None:
        return parse_err
    try:
        journey = transition_journey_status(
            journey_id,
            target_status="PAUSED",
            allowed_from=frozenset({"CREATED", "ACTIVE"}),
            event_type="journey_paused",
            expected_version=payload.get("expected_version"),
            reason=payload.get("reason"),
            student_id=authorized_id,
        )
        return jsonify({"status": "success", "journey": journey}), 200
    except JourneyServiceError as exc:
        return _handle_service_error(exc)


@learning_journeys_bp.post("/api/v1/journeys/<int:journey_id>/resume")
@_require_student_or_internal
def resume_journey_route(journey_id: int):
    authorized_id, auth_err = _authorized_student_scope(None)
    if auth_err is not None:
        return auth_err
    payload, parse_err = _optional_json_body()
    if parse_err is not None:
        return parse_err
    try:
        journey = transition_journey_status(
            journey_id,
            target_status="ACTIVE",
            allowed_from=frozenset({"CREATED", "PAUSED"}),
            event_type="journey_resumed",
            expected_version=payload.get("expected_version"),
            reason=payload.get("reason"),
            student_id=authorized_id,
        )
        return jsonify({"status": "success", "journey": journey}), 200
    except JourneyServiceError as exc:
        return _handle_service_error(exc)


@learning_journeys_bp.post("/api/v1/journeys/<int:journey_id>/complete")
@_require_student_or_internal
def complete_journey_route(journey_id: int):
    authorized_id, auth_err = _authorized_student_scope(None)
    if auth_err is not None:
        return auth_err
    payload, parse_err = _optional_json_body()
    if parse_err is not None:
        return parse_err
    try:
        journey = transition_journey_status(
            journey_id,
            target_status="COMPLETED",
            allowed_from=frozenset({"CREATED", "ACTIVE", "PAUSED"}),
            event_type="journey_completed",
            expected_version=payload.get("expected_version"),
            reason=payload.get("reason"),
            student_id=authorized_id,
        )
        return jsonify({"status": "success", "journey": journey}), 200
    except JourneyServiceError as exc:
        return _handle_service_error(exc)


@learning_journeys_bp.post("/api/v1/journeys/<int:journey_id>/cancel")
@_require_student_or_internal
def cancel_journey_route(journey_id: int):
    authorized_id, auth_err = _authorized_student_scope(None)
    if auth_err is not None:
        return auth_err
    payload, parse_err = _optional_json_body()
    if parse_err is not None:
        return parse_err
    try:
        journey = transition_journey_status(
            journey_id,
            target_status="CANCELLED",
            allowed_from=frozenset({"CREATED", "ACTIVE", "PAUSED"}),
            event_type="journey_cancelled",
            expected_version=payload.get("expected_version"),
            reason=payload.get("reason"),
            student_id=authorized_id,
        )
        return jsonify({"status": "success", "journey": journey}), 200
    except JourneyServiceError as exc:
        return _handle_service_error(exc)


@learning_journeys_bp.get("/api/v1/journeys/<int:journey_id>/history")
@_require_student_or_internal
def get_journey_history_route(journey_id: int):
    authorized_id, auth_err = _authorized_student_scope(None)
    if auth_err is not None:
        return auth_err
    try:
        history = get_journey_history(journey_id, student_id=authorized_id)
        return jsonify({"status": "success", "history": history, "count": len(history)}), 200
    except JourneyServiceError as exc:
        return _handle_service_error(exc)


# ---------------------------------------------------------------------------
# Ordered Learning Journey Activities
# ---------------------------------------------------------------------------


@learning_journeys_bp.post("/api/v1/journeys/<int:journey_id>/activities")
@_require_student_or_internal
def add_journey_activity_route(journey_id: int):
    authorized_id, auth_err = _authorized_student_scope(None)
    if auth_err is not None:
        return auth_err
    payload, parse_err = parse_json_body()
    if parse_err is not None:
        return parse_err
    try:
        activity = add_journey_activity(journey_id, payload, student_id=authorized_id)
        return jsonify({"status": "success", "activity": activity}), 201
    except JourneyServiceError as exc:
        return _handle_service_error(exc)


@learning_journeys_bp.get("/api/v1/journeys/<int:journey_id>/activities")
@_require_student_or_internal
def list_journey_activities_route(journey_id: int):
    authorized_id, auth_err = _authorized_student_scope(None)
    if auth_err is not None:
        return auth_err
    try:
        activities = list_journey_activities(journey_id, student_id=authorized_id)
        return jsonify({"status": "success", "activities": activities, "count": len(activities)}), 200
    except JourneyServiceError as exc:
        return _handle_service_error(exc)


@learning_journeys_bp.post("/api/v1/journey-activities/<int:activity_id>/start")
@_require_student_or_internal
def start_journey_activity_route(activity_id: int):
    authorized_id, auth_err = _authorized_student_scope(None)
    if auth_err is not None:
        return auth_err
    payload, parse_err = _optional_json_body()
    if parse_err is not None:
        return parse_err
    try:
        activity, replayed = start_journey_activity(
            activity_id,
            student_id=authorized_id,
            activity_event_id=payload.get("activity_event_id"),
        )
        return (
            jsonify(
                {
                    "status": "success",
                    "activity": activity,
                    "idempotent_replay": replayed,
                }
            ),
            200,
        )
    except JourneyServiceError as exc:
        return _handle_service_error(exc)


@learning_journeys_bp.post("/api/v1/journey-activities/<int:activity_id>/complete")
@_require_student_or_internal
def complete_journey_activity_route(activity_id: int):
    authorized_id, auth_err = _authorized_student_scope(None)
    if auth_err is not None:
        return auth_err
    payload, parse_err = _optional_json_body()
    if parse_err is not None:
        return parse_err
    try:
        activity, replayed = complete_journey_activity(
            activity_id,
            payload=payload,
            student_id=authorized_id,
        )
        return (
            jsonify(
                {
                    "status": "success",
                    "activity": activity,
                    "idempotent_replay": replayed,
                }
            ),
            200,
        )
    except JourneyServiceError as exc:
        return _handle_service_error(exc)


@learning_journeys_bp.post("/api/v1/journey-activities/<int:activity_id>/skip")
@_require_student_or_internal
def skip_journey_activity_route(activity_id: int):
    authorized_id, auth_err = _authorized_student_scope(None)
    if auth_err is not None:
        return auth_err
    payload, parse_err = _optional_json_body()
    if parse_err is not None:
        return parse_err
    try:
        activity = skip_journey_activity(activity_id, payload=payload, student_id=authorized_id)
        return jsonify({"status": "success", "activity": activity}), 200
    except JourneyServiceError as exc:
        return _handle_service_error(exc)


# ---------------------------------------------------------------------------
# AI Decision Records, Interventions & Orchestrator Learner State
# ---------------------------------------------------------------------------


@learning_journeys_bp.post("/api/v1/students/<student_id>/ai-decisions")
@_require_student_or_internal
def record_ai_decision_route(student_id: str):
    authorized_id, auth_err = _authorized_student_scope(student_id)
    if auth_err is not None:
        return auth_err
    payload, parse_err = parse_json_body()
    if parse_err is not None:
        return parse_err
    try:
        decision, replayed = record_ai_decision(authorized_id or student_id, payload)
        return (
            jsonify(
                {
                    "status": "success",
                    "decision": decision,
                    "idempotent_replay": replayed,
                }
            ),
            200 if replayed else 201,
        )
    except JourneyServiceError as exc:
        return _handle_service_error(exc)


@learning_journeys_bp.get("/api/v1/students/<student_id>/ai-decisions")
@_require_student_or_internal
def list_ai_decisions_route(student_id: str):
    authorized_id, auth_err = _authorized_student_scope(student_id)
    if auth_err is not None:
        return auth_err
    journey_id_raw = request.args.get("journey_id")
    journey_id = None
    if journey_id_raw is not None:
        try:
            journey_id = int(journey_id_raw)
        except ValueError:
            return error_response("Query parameter 'journey_id' must be an integer.", 400)
    try:
        decisions = list_student_ai_decisions(authorized_id or student_id, journey_id=journey_id)
        return jsonify({"status": "success", "decisions": decisions, "count": len(decisions)}), 200
    except JourneyServiceError as exc:
        return _handle_service_error(exc)


@learning_journeys_bp.post("/api/v1/students/<student_id>/interventions")
@_require_student_or_internal
def create_intervention_route(student_id: str):
    authorized_id, auth_err = _authorized_student_scope(student_id)
    if auth_err is not None:
        return auth_err
    payload, parse_err = parse_json_body()
    if parse_err is not None:
        return parse_err
    try:
        intervention, replayed = create_learning_intervention(authorized_id or student_id, payload)
        return (
            jsonify(
                {
                    "status": "success",
                    "intervention": intervention,
                    "idempotent_replay": replayed,
                }
            ),
            200 if replayed else 201,
        )
    except JourneyServiceError as exc:
        return _handle_service_error(exc)


@learning_journeys_bp.get("/api/v1/students/<student_id>/interventions")
@_require_student_or_internal
def list_interventions_route(student_id: str):
    authorized_id, auth_err = _authorized_student_scope(student_id)
    if auth_err is not None:
        return auth_err
    status_filter = request.args.get("status")
    try:
        interventions = list_student_interventions(authorized_id or student_id, status=status_filter)
        return jsonify({"status": "success", "interventions": interventions, "count": len(interventions)}), 200
    except JourneyServiceError as exc:
        return _handle_service_error(exc)


@learning_journeys_bp.patch("/api/v1/interventions/<int:intervention_id>")
@_require_student_or_internal
def update_intervention_route(intervention_id: int):
    authorized_id, auth_err = _authorized_student_scope(None)
    if auth_err is not None:
        return auth_err
    payload, parse_err = parse_json_body()
    if parse_err is not None:
        return parse_err
    try:
        intervention = update_learning_intervention(
            intervention_id,
            payload,
            student_id=authorized_id,
        )
        return jsonify({"status": "success", "intervention": intervention}), 200
    except JourneyServiceError as exc:
        return _handle_service_error(exc)


@learning_journeys_bp.get("/api/v1/students/<student_id>/learner-state")
@_require_student_or_internal
def get_learner_state_route(student_id: str):
    authorized_id, auth_err = _authorized_student_scope(student_id)
    if auth_err is not None:
        return auth_err
    try:
        state = get_orchestrator_learner_state(authorized_id or student_id)
        return jsonify({"status": "success", "learner_state": state}), 200
    except JourneyServiceError as exc:
        return _handle_service_error(exc)
