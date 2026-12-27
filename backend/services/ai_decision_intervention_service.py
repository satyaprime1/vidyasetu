"""AI Decision Persistence, Intervention Outcome & Orchestrator Learner-State Service (Round 10)."""

from __future__ import annotations

import uuid
from typing import Any

from config import Config
from database import db_session, db_transaction
from services.learner_evidence_service import (
    get_learner_evidence_by_topic,
    get_learner_evidence_summary,
)
from services.learning_journey_service import (
    ConflictError,
    NotFoundError,
    ValidationError,
    _dump_json,
    _ensure_student_exists,
    _load_json,
    _utc_now,
    list_student_journeys,
    list_student_learning_goals,
)

INTERVENTION_STATUSES = frozenset({"active", "completed", "cancelled"})
OUTCOME_STATUSES = frozenset({"pending", "improved", "unchanged", "declined", "inconclusive"})


def _serialize_decision(row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "decision_id": row["decision_id"],
        "student_id": row["student_id"],
        "journey_id": row["journey_id"],
        "activity_id": row["activity_id"],
        "selected_action": row["selected_action"],
        "selected_ai_module": row["selected_ai_module"],
        "rationale_summary": row["rationale_summary"],
        "evidence_refs": _load_json(row["evidence_refs_json"], []),
        "execution_status": row["execution_status"],
        "decided_at": row["decided_at"],
        "created_at": row["created_at"],
    }


def _serialize_intervention(row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "intervention_id": row["intervention_id"],
        "student_id": row["student_id"],
        "journey_id": row["journey_id"],
        "activity_id": row["activity_id"],
        "starting_assessment_id": row["starting_assessment_id"],
        "subsequent_assessment_id": row["subsequent_assessment_id"],
        "status": row["status"],
        "outcome_status": row["outcome_status"],
        "outcome_metrics": _load_json(row["outcome_metrics_json"], {}),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "completed_at": row["completed_at"],
    }


def record_ai_decision(student_id: str, payload: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    selected_action = payload.get("selected_action")
    if not isinstance(selected_action, str) or not selected_action.strip():
        raise ValidationError("Field 'selected_action' must be a non-empty string.")

    selected_ai_module = payload.get("selected_ai_module")
    if not isinstance(selected_ai_module, str) or not selected_ai_module.strip():
        raise ValidationError("Field 'selected_ai_module' must be a non-empty string.")

    decision_id = payload.get("decision_id") or f"dec-{uuid.uuid4().hex[:12]}"
    evidence_refs = payload.get("evidence_refs", [])
    if not isinstance(evidence_refs, list):
        raise ValidationError("Field 'evidence_refs' must be a list.")

    with db_transaction() as conn:
        _ensure_student_exists(conn, student_id)
        existing = conn.execute(
            "SELECT * FROM ai_decision_records WHERE decision_id = ?",
            (decision_id,),
        ).fetchone()
        if existing is not None:
            if existing["student_id"] != student_id:
                raise ConflictError(f"decision_id '{decision_id}' belongs to another student.")
            return _serialize_decision(existing), True

        journey_id = payload.get("journey_id")
        if journey_id is not None:
            j_row = conn.execute(
                "SELECT id, student_id FROM learning_journeys WHERE id = ?",
                (journey_id,),
            ).fetchone()
            if j_row is None or j_row["student_id"] != student_id:
                raise NotFoundError(f"Learning journey {journey_id} not found for student '{student_id}'.")

        activity_id = payload.get("activity_id")
        if activity_id is not None:
            a_row = conn.execute(
                "SELECT id, student_id FROM learning_journey_activities WHERE id = ?",
                (activity_id,),
            ).fetchone()
            if a_row is None or a_row["student_id"] != student_id:
                raise NotFoundError(f"Journey activity {activity_id} not found for student '{student_id}'.")

        now = _utc_now()
        cursor = conn.execute(
            """
            INSERT INTO ai_decision_records (
                decision_id, student_id, journey_id, activity_id,
                selected_action, selected_ai_module, rationale_summary,
                evidence_refs_json, execution_status, decided_at, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                decision_id,
                student_id,
                journey_id,
                activity_id,
                selected_action.strip(),
                selected_ai_module.strip(),
                payload.get("rationale_summary"),
                _dump_json(evidence_refs, "[]"),
                payload.get("execution_status", "recorded"),
                payload.get("decided_at") or now,
                now,
            ),
        )
        row = conn.execute("SELECT * FROM ai_decision_records WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return _serialize_decision(row), False


def list_student_ai_decisions(student_id: str, journey_id: int | None = None) -> list[dict[str, Any]]:
    with db_session() as conn:
        _ensure_student_exists(conn, student_id)
        if journey_id is not None:
            rows = conn.execute(
                """
                SELECT * FROM ai_decision_records
                WHERE student_id = ? AND journey_id = ?
                ORDER BY decided_at DESC, id DESC
                """,
                (student_id, journey_id),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT * FROM ai_decision_records
                WHERE student_id = ?
                ORDER BY decided_at DESC, id DESC
                """,
                (student_id,),
            ).fetchall()
        return [_serialize_decision(r) for r in rows]


def create_learning_intervention(student_id: str, payload: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    intervention_id = payload.get("intervention_id") or f"intv-{uuid.uuid4().hex[:12]}"
    status = payload.get("status", "active")
    if status not in INTERVENTION_STATUSES:
        raise ValidationError(f"Field 'status' must be one of {sorted(INTERVENTION_STATUSES)}.")

    outcome_status = payload.get("outcome_status", "pending")
    if outcome_status not in OUTCOME_STATUSES:
        raise ValidationError(f"Field 'outcome_status' must be one of {sorted(OUTCOME_STATUSES)}.")

    outcome_metrics = payload.get("outcome_metrics") if payload.get("outcome_metrics") is not None else {}
    if not isinstance(outcome_metrics, dict):
        raise ValidationError("Field 'outcome_metrics' must be a JSON object.")

    with db_transaction() as conn:
        _ensure_student_exists(conn, student_id)
        existing = conn.execute(
            "SELECT * FROM learning_interventions WHERE intervention_id = ?",
            (intervention_id,),
        ).fetchone()
        if existing is not None:
            if existing["student_id"] != student_id:
                raise ConflictError(f"intervention_id '{intervention_id}' belongs to another student.")
            return _serialize_intervention(existing), True

        journey_id = payload.get("journey_id")
        if journey_id is not None:
            j_row = conn.execute(
                "SELECT id, student_id FROM learning_journeys WHERE id = ?",
                (journey_id,),
            ).fetchone()
            if j_row is None or j_row["student_id"] != student_id:
                raise NotFoundError(f"Learning journey {journey_id} not found for student '{student_id}'.")

        activity_id = payload.get("activity_id")
        if activity_id is not None:
            a_row = conn.execute(
                "SELECT id, student_id FROM learning_journey_activities WHERE id = ?",
                (activity_id,),
            ).fetchone()
            if a_row is None or a_row["student_id"] != student_id:
                raise NotFoundError(f"Journey activity {activity_id} not found for student '{student_id}'.")

        starting_assessment_id = payload.get("starting_assessment_id")
        if starting_assessment_id is not None:
            if conn.execute("SELECT id FROM assessments WHERE id = ?", (starting_assessment_id,)).fetchone() is None:
                raise NotFoundError(f"Assessment {starting_assessment_id} not found.")

        subsequent_assessment_id = payload.get("subsequent_assessment_id")
        if subsequent_assessment_id is not None:
            if conn.execute("SELECT id FROM assessments WHERE id = ?", (subsequent_assessment_id,)).fetchone() is None:
                raise NotFoundError(f"Assessment {subsequent_assessment_id} not found.")

        now = _utc_now()
        completed_at = now if status == "completed" else None
        cursor = conn.execute(
            """
            INSERT INTO learning_interventions (
                intervention_id, student_id, journey_id, activity_id,
                starting_assessment_id, subsequent_assessment_id,
                status, outcome_status, outcome_metrics_json,
                created_at, updated_at, completed_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                intervention_id,
                student_id,
                journey_id,
                activity_id,
                starting_assessment_id,
                subsequent_assessment_id,
                status,
                outcome_status,
                _dump_json(outcome_metrics),
                now,
                now,
                completed_at,
            ),
        )
        row = conn.execute("SELECT * FROM learning_interventions WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return _serialize_intervention(row), False


def list_student_interventions(student_id: str, status: str | None = None) -> list[dict[str, Any]]:
    if status is not None and status not in INTERVENTION_STATUSES:
        raise ValidationError(f"Field 'status' must be one of {sorted(INTERVENTION_STATUSES)}.")

    with db_session() as conn:
        _ensure_student_exists(conn, student_id)
        if status is not None:
            rows = conn.execute(
                """
                SELECT * FROM learning_interventions
                WHERE student_id = ? AND status = ?
                ORDER BY created_at DESC, id DESC
                """,
                (student_id, status),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT * FROM learning_interventions
                WHERE student_id = ?
                ORDER BY created_at DESC, id DESC
                """,
                (student_id,),
            ).fetchall()
        return [_serialize_intervention(r) for r in rows]


def update_learning_intervention(
    intervention_id: int,
    payload: dict[str, Any],
    student_id: str | None = None,
) -> dict[str, Any]:
    with db_transaction() as conn:
        row = conn.execute("SELECT * FROM learning_interventions WHERE id = ?", (intervention_id,)).fetchone()
        if row is None or (student_id is not None and row["student_id"] != student_id):
            raise NotFoundError(f"Learning intervention {intervention_id} not found.")

        status = payload.get("status", row["status"])
        if status not in INTERVENTION_STATUSES:
            raise ValidationError(f"Field 'status' must be one of {sorted(INTERVENTION_STATUSES)}.")

        outcome_status = payload.get("outcome_status", row["outcome_status"])
        if outcome_status not in OUTCOME_STATUSES:
            raise ValidationError(f"Field 'outcome_status' must be one of {sorted(OUTCOME_STATUSES)}.")

        subsequent_assessment_id = payload.get("subsequent_assessment_id", row["subsequent_assessment_id"])
        if subsequent_assessment_id is not None:
            if conn.execute("SELECT id FROM assessments WHERE id = ?", (subsequent_assessment_id,)).fetchone() is None:
                raise NotFoundError(f"Assessment {subsequent_assessment_id} not found.")

        outcome_metrics = (
            payload["outcome_metrics"]
            if "outcome_metrics" in payload
            else _load_json(row["outcome_metrics_json"], {})
        )
        if not isinstance(outcome_metrics, dict):
            raise ValidationError("Field 'outcome_metrics' must be a JSON object.")

        now = _utc_now()
        completed_at = now if status == "completed" and row["completed_at"] is None else row["completed_at"]

        conn.execute(
            """
            UPDATE learning_interventions
            SET status = ?, outcome_status = ?, subsequent_assessment_id = ?,
                outcome_metrics_json = ?, updated_at = ?, completed_at = ?
            WHERE id = ?
            """,
            (
                status,
                outcome_status,
                subsequent_assessment_id,
                _dump_json(outcome_metrics),
                now,
                completed_at,
                intervention_id,
            ),
        )
        updated = conn.execute("SELECT * FROM learning_interventions WHERE id = ?", (intervention_id,)).fetchone()
        return _serialize_intervention(updated)


def get_orchestrator_learner_state(student_id: str) -> dict[str, Any]:
    """Consolidated learner-state snapshot for Satya's AI Learning Journey Orchestrator."""
    with db_session() as conn:
        _ensure_student_exists(conn, student_id)

    evidence_summary = get_learner_evidence_summary(Config.DATABASE_PATH, student_id)
    evidence_by_topic = get_learner_evidence_by_topic(Config.DATABASE_PATH, student_id)
    goals = list_student_learning_goals(student_id)
    journeys = list_student_journeys(student_id)
    recent_decisions = list_student_ai_decisions(student_id)[:10]
    interventions = list_student_interventions(student_id)[:10]

    return {
        "student_id": student_id,
        "generated_at": _utc_now(),
        "evidence_summary": evidence_summary,
        "topic_evidence": evidence_by_topic,
        "learning_goals": goals,
        "learning_journeys": journeys,
        "recent_ai_decisions": recent_decisions,
        "interventions": interventions,
    }
