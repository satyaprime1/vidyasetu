"""Tests for Round 10 Unified Learning Journey Management Infrastructure."""

from __future__ import annotations

import pytest

from app import create_app
from config import Config
from database import db_transaction, init_db
from services.auth_service import create_enrollment_token, enroll_with_token
from services.learning_journey_service import ACTIVITY_TYPES
from services.token_service import issue_token_pair


@pytest.fixture()
def app_and_client(tmp_path, monkeypatch):
    db_path = tmp_path / "test_round10.db"
    monkeypatch.setattr(Config, "DATABASE_PATH", str(db_path))
    app = create_app(
        config_overrides={
            "TESTING": True,
            "DATABASE_PATH": str(db_path),
            "AUTH_REQUIRED": True,
            "INTERNAL_SERVICE_API_KEY": "round10-internal-key",
        }
    )
    init_db(str(db_path))
    with app.app_context():
        for sid in ("stu-r10-1", "stu-r10-2"):
            tok = create_enrollment_token(str(db_path), sid, role="student")
            enroll_with_token(str(db_path), tok["enrollment_token"], f"user_{sid}", "StrongPass!123")
    return app, app.test_client()


def _student_headers(app, student_id: str = "stu-r10-1") -> dict[str, str]:
    with app.app_context():
        with db_transaction() as conn:
            row = conn.execute(
                "SELECT id FROM auth_accounts WHERE student_id = ?",
                (student_id,),
            ).fetchone()
            pair = issue_token_pair(app.config["DATABASE_PATH"], row["id"], conn=conn)
    return {"Authorization": f"Bearer {pair['access_token']}"}


def _internal_headers(app) -> dict[str, str]:
    return {"X-Internal-Service-Key": app.config["INTERNAL_SERVICE_API_KEY"]}


def test_goals_crud_and_priority_ordering(app_and_client):
    app, client = app_and_client
    headers = _student_headers(app)

    r1 = client.post(
        "/api/v1/students/stu-r10-1/learning-goals",
        json={"title": "Master Algebra", "subject": "Mathematics", "priority": 2},
        headers=headers,
    )
    assert r1.status_code == 201
    g1_id = r1.get_json()["goal"]["id"]

    r2 = client.post(
        "/api/v1/students/stu-r10-1/learning-goals",
        json={"title": "Fractions Foundation", "subject": "Mathematics", "priority": 1},
        headers=headers,
    )
    assert r2.status_code == 201

    list_resp = client.get("/api/v1/students/stu-r10-1/learning-goals", headers=headers)
    assert list_resp.status_code == 200
    goals = list_resp.get_json()["goals"]
    assert len(goals) == 2
    assert goals[0]["priority"] == 1
    assert goals[1]["priority"] == 2

    upd = client.patch(
        f"/api/v1/learning-goals/{g1_id}",
        json={"status": "completed", "priority": 1},
        headers=headers,
    )
    assert upd.status_code == 200
    assert upd.get_json()["goal"]["status"] == "completed"


def test_journey_creation_idempotency_and_all_activity_types(app_and_client):
    app, client = app_and_client
    internal = _internal_headers(app)

    activities_payload = [
        {"activity_type": act_type, "title": f"Step {idx} - {act_type}", "sequence_number": idx}
        for idx, act_type in enumerate(sorted(ACTIVITY_TYPES), start=1)
    ]
    body = {
        "title": "Class 8 Algebra Recovery Journey",
        "description": "AI-orchestrated journey",
        "idempotency_key": "idem-jrn-001",
        "activities": activities_payload,
    }

    r1 = client.post("/api/v1/students/stu-r10-1/journeys", json=body, headers=internal)
    assert r1.status_code == 201
    data1 = r1.get_json()
    assert data1["idempotent_replay"] is False
    assert data1["journey"]["status"] == "CREATED"
    assert len(data1["journey"]["activities"]) == 11

    r2 = client.post("/api/v1/students/stu-r10-1/journeys", json=body, headers=internal)
    assert r2.status_code == 200
    data2 = r2.get_json()
    assert data2["idempotent_replay"] is True
    assert data2["journey"]["id"] == data1["journey"]["id"]


def test_journey_lifecycle_optimistic_concurrency_and_history(app_and_client):
    app, client = app_and_client
    headers = _student_headers(app)

    created = client.post(
        "/api/v1/students/stu-r10-1/journeys",
        json={
            "title": "Science Chapter 1",
            "activities": [{"activity_type": "lesson_reading", "title": "Read Ch 1"}],
        },
        headers=headers,
    ).get_json()["journey"]
    jid = created["id"]
    act_id = created["activities"][0]["id"]

    # Starting first activity transitions CREATED -> ACTIVE
    s_resp = client.post(
        f"/api/v1/journey-activities/{act_id}/start",
        json={"activity_event_id": "evt-start-1"},
        headers=headers,
    )
    assert s_resp.status_code == 200
    assert s_resp.get_json()["activity"]["status"] == "active"

    # Idempotent replay on activity start
    s_replay = client.post(
        f"/api/v1/journey-activities/{act_id}/start",
        json={"activity_event_id": "evt-start-1"},
        headers=headers,
    )
    assert s_replay.status_code == 200
    assert s_replay.get_json()["idempotent_replay"] is True

    # Stale expected_version returns 409 Conflict
    stale_patch = client.patch(
        f"/api/v1/journeys/{jid}",
        json={"title": "Updated Title", "expected_version": 1},
        headers=headers,
    )
    assert stale_patch.status_code == 409

    # Valid expected_version=2 succeeds and increments to 3
    ok_patch = client.patch(
        f"/api/v1/journeys/{jid}",
        json={"title": "Updated Title", "expected_version": 2},
        headers=headers,
    )
    assert ok_patch.status_code == 200
    assert ok_patch.get_json()["journey"]["version"] == 3

    # Pause -> Resume -> Complete
    assert client.post(f"/api/v1/journeys/{jid}/pause", json={"expected_version": 3}, headers=headers).status_code == 200
    assert client.post(f"/api/v1/journeys/{jid}/resume", json={"expected_version": 4}, headers=headers).status_code == 200
    comp = client.post(f"/api/v1/journeys/{jid}/complete", json={"expected_version": 5}, headers=headers)
    assert comp.status_code == 200
    assert comp.get_json()["journey"]["status"] == "COMPLETED"
    assert comp.get_json()["journey"]["completed_at"] is not None

    # Invalid transition from COMPLETED -> PAUSED returns 409
    assert client.post(f"/api/v1/journeys/{jid}/pause", headers=headers).status_code == 409

    hist = client.get(f"/api/v1/journeys/{jid}/history", headers=headers)
    assert hist.status_code == 200
    assert hist.get_json()["count"] >= 6


def test_activity_complete_skip_and_validation(app_and_client):
    app, client = app_and_client
    headers = _student_headers(app)

    jid = client.post(
        "/api/v1/students/stu-r10-1/journeys",
        json={"title": "Activity Flow"},
        headers=headers,
    ).get_json()["journey"]["id"]

    # Invalid activity type rejected
    bad_act = client.post(
        f"/api/v1/journeys/{jid}/activities",
        json={"activity_type": "unknown_type", "title": "Bad"},
        headers=headers,
    )
    assert bad_act.status_code == 400

    a1 = client.post(
        f"/api/v1/journeys/{jid}/activities",
        json={"activity_type": "practice_quiz", "title": "Quiz 1", "sequence_number": 1},
        headers=headers,
    ).get_json()["activity"]

    # Duplicate sequence_number returns 409
    dup_seq = client.post(
        f"/api/v1/journeys/{jid}/activities",
        json={"activity_type": "revision_session", "title": "Rev", "sequence_number": 1},
        headers=headers,
    )
    assert dup_seq.status_code == 409

    a2 = client.post(
        f"/api/v1/journeys/{jid}/activities",
        json={"activity_type": "telugu_explanation", "title": "Telugu Help", "sequence_number": 2},
        headers=headers,
    ).get_json()["activity"]

    c1 = client.post(
        f"/api/v1/journey-activities/{a1['id']}/complete",
        json={"activity_event_id": "evt-comp-1", "outcome": {"score": 90}},
        headers=headers,
    )
    assert c1.status_code == 200
    assert c1.get_json()["activity"]["status"] == "completed"

    c1_replay = client.post(
        f"/api/v1/journey-activities/{a1['id']}/complete",
        json={"activity_event_id": "evt-comp-1"},
        headers=headers,
    )
    assert c1_replay.status_code == 200
    assert c1_replay.get_json()["idempotent_replay"] is True

    sk2 = client.post(
        f"/api/v1/journey-activities/{a2['id']}/skip",
        json={"reason": "Already understood"},
        headers=headers,
    )
    assert sk2.status_code == 200
    assert sk2.get_json()["activity"]["status"] == "skipped"


def test_ai_decisions_interventions_and_learner_state(app_and_client):
    app, client = app_and_client
    internal = _internal_headers(app)

    jid = client.post(
        "/api/v1/students/stu-r10-1/journeys",
        json={"title": "Intervention Journey"},
        headers=internal,
    ).get_json()["journey"]["id"]

    dec = client.post(
        "/api/v1/students/stu-r10-1/ai-decisions",
        json={
            "decision_id": "dec-r10-001",
            "journey_id": jid,
            "selected_action": "assign_telugu_explanation",
            "selected_ai_module": "bilingual_explainer",
            "rationale_summary": "Low fraction quiz score",
            "evidence_refs": ["quiz_attempt:12"],
        },
        headers=internal,
    )
    assert dec.status_code == 201

    dec_replay = client.post(
        "/api/v1/students/stu-r10-1/ai-decisions",
        json={
            "decision_id": "dec-r10-001",
            "selected_action": "assign_telugu_explanation",
            "selected_ai_module": "bilingual_explainer",
        },
        headers=internal,
    )
    assert dec_replay.status_code == 200
    assert dec_replay.get_json()["idempotent_replay"] is True

    intv = client.post(
        "/api/v1/students/stu-r10-1/interventions",
        json={"intervention_id": "intv-r10-001", "journey_id": jid},
        headers=internal,
    )
    assert intv.status_code == 201
    intv_db_id = intv.get_json()["intervention"]["id"]

    upd = client.patch(
        f"/api/v1/interventions/{intv_db_id}",
        json={
            "status": "completed",
            "outcome_status": "improved",
            "outcome_metrics": {"score_delta": 22.5},
        },
        headers=internal,
    )
    assert upd.status_code == 200
    assert upd.get_json()["intervention"]["outcome_status"] == "improved"

    state = client.get("/api/v1/students/stu-r10-1/learner-state", headers=internal)
    assert state.status_code == 200
    ls = state.get_json()["learner_state"]
    assert ls["student_id"] == "stu-r10-1"
    assert len(ls["learning_journeys"]) == 1
    assert len(ls["recent_ai_decisions"]) == 1
    assert len(ls["interventions"]) == 1


def test_authorization_and_ownership_isolation(app_and_client):
    app, client = app_and_client
    h1 = _student_headers(app, "stu-r10-1")
    h2 = _student_headers(app, "stu-r10-2")

    # Unauthenticated request rejected
    assert client.get("/api/v1/students/stu-r10-1/journeys").status_code == 401

    jid = client.post(
        "/api/v1/students/stu-r10-1/journeys",
        json={"title": "Private Journey"},
        headers=h1,
    ).get_json()["journey"]["id"]

    # Student 2 cannot read Student 1's journey
    assert client.get(f"/api/v1/journeys/{jid}", headers=h2).status_code == 404
    assert client.get("/api/v1/students/stu-r10-1/learner-state", headers=h2).status_code == 403
