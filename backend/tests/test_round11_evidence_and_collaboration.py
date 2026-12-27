"""Tests for Round 11 Unified Learning Evidence, Skill Passport & Collaboration Backend."""

from __future__ import annotations

import pytest

from app import create_app
from config import Config
from database import db_transaction, init_db
from services.auth_service import create_enrollment_token, enroll_with_token
from services.token_service import issue_token_pair


@pytest.fixture()
def app_and_client(tmp_path, monkeypatch):
    db_path = tmp_path / "test_round11.db"
    monkeypatch.setattr(Config, "DATABASE_PATH", str(db_path))
    app = create_app(
        config_overrides={
            "TESTING": True,
            "DATABASE_PATH": str(db_path),
            "AUTH_REQUIRED": True,
            "INTERNAL_SERVICE_API_KEY": "round11-internal-key",
        }
    )
    init_db(str(db_path))
    with app.app_context():
        with db_transaction() as conn:
            conn.execute(
                """
                INSERT INTO lessons (lesson_code, subject, grade, title, content_en)
                VALUES ('L-R11-1', 'Mathematics', 'Class 8', 'Linear Equations', 'Lesson body')
                """
            )
        for sid in ("stu-r11-1", "stu-r11-2", "stu-r11-3"):
            tok = create_enrollment_token(str(db_path), sid, role="student")
            enroll_with_token(str(db_path), tok["enrollment_token"], f"user_{sid}", "StrongPass!123")
    return app, app.test_client()


def _student_headers(app, student_id: str) -> dict[str, str]:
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


def test_unified_evidence_across_sources_and_filtering(app_and_client):
    app, client = app_and_client
    h1 = _student_headers(app, "stu-r11-1")
    internal = _internal_headers(app)

    # Seed Round 10 journey activity + Round 11 competency evidence + peer teaching + discussion
    client.post(
        "/api/v1/students/stu-r11-1/journeys",
        json={
            "title": "Math Journey",
            "activities": [{"activity_type": "lesson_reading", "title": "Read Linear Eq", "lesson_id": 1}],
        },
        headers=h1,
    )
    client.post(
        "/api/v1/students/stu-r11-1/competencies/evidence",
        json={
            "competency_code": "MATH.ALG.01",
            "competency_name": "Solve one-variable linear equations",
            "source_module": "quiz",
            "source_record_id": "qa-101",
            "lesson_id": 1,
            "verification_status": "verified",
        },
        headers=internal,
    )
    client.post(
        "/api/v1/peer-teaching/sessions",
        json={
            "teacher_student_id": "stu-r11-1",
            "learner_student_id": "stu-r11-2",
            "lesson_id": 1,
            "topic": "Linear Equations",
        },
        headers=h1,
    )
    disc_id = client.post(
        "/api/v1/socratic-discussions",
        json={"title": "Why balance both sides?", "lesson_id": 1, "topic": "Linear Equations"},
        headers=h1,
    ).get_json()["discussion"]["id"]
    client.post(
        f"/api/v1/socratic-discussions/{disc_id}/messages",
        json={"content": "Because equality requires preserving the balance."},
        headers=h1,
    )

    sources_resp = client.get("/api/v1/unified-evidence/sources", headers=h1)
    assert sources_resp.status_code == 200
    assert sources_resp.get_json()["count"] == 13

    ev_resp = client.get("/api/v1/students/stu-r11-1/unified-evidence?limit=20", headers=h1)
    assert ev_resp.status_code == 200
    body = ev_resp.get_json()
    types = {item["evidence_type"] for item in body["evidence"]}
    assert {"journey_activity", "competency_evidence", "peer_teaching", "socratic_discussion"}.issubset(types)

    filtered = client.get(
        "/api/v1/students/stu-r11-1/unified-evidence?evidence_type=competency_evidence&verification_status=verified",
        headers=h1,
    )
    assert filtered.status_code == 200
    assert filtered.get_json()["pagination"]["total_records"] == 1


def test_competency_deduplication_and_skill_passport_verification_rules(app_and_client):
    app, client = app_and_client
    h1 = _student_headers(app, "stu-r11-1")
    internal = _internal_headers(app)

    payload = {
        "competency_code": "MATH.ALG.02",
        "competency_name": "Graph linear functions",
        "source_module": "assessments",
        "source_record_id": "att-55",
        "verification_status": "pending",
    }
    r1 = client.post("/api/v1/students/stu-r11-1/competencies/evidence", json=payload, headers=internal)
    assert r1.status_code == 201
    r2 = client.post("/api/v1/students/stu-r11-1/competencies/evidence", json=payload, headers=internal)
    assert r2.status_code == 200
    assert r2.get_json()["idempotent_replay"] is True

    # Student cannot mark ai_inferred_competency as verified
    forbidden = client.post(
        "/api/v1/students/stu-r11-1/skill-passport",
        json={
            "competency_code": "MATH.ALG.02",
            "title": "Graph linear functions",
            "claim_type": "ai_inferred_competency",
            "verification_status": "verified",
        },
        headers=h1,
    )
    assert forbidden.status_code == 403

    # AI service can record unverified AI-inferred competency
    inferred = client.post(
        "/api/v1/students/stu-r11-1/skill-passport",
        json={
            "competency_code": "MATH.ALG.02",
            "title": "Graph linear functions",
            "claim_type": "ai_inferred_competency",
            "verification_status": "unverified",
            "evidence_refs": ["competency_evidence:1"],
        },
        headers=internal,
    )
    assert inferred.status_code == 200

    # Authorised verifier records verified achievement
    verified = client.post(
        "/api/v1/students/stu-r11-1/skill-passport",
        json={
            "competency_code": "MATH.ALG.01",
            "title": "Linear Equations Mastery",
            "claim_type": "verified_achievement",
            "verification_status": "verified",
        },
        headers=internal,
    )
    assert verified.status_code == 200

    passport = client.get("/api/v1/students/stu-r11-1/skill-passport", headers=h1).get_json()["skill_passport"]
    assert len(passport["verified_achievements"]) == 1
    assert len(passport["ai_inferred_competencies"]) == 1
    assert len(passport["history"]) >= 3


def test_collaborative_groups_membership_roles_and_isolation(app_and_client):
    app, client = app_and_client
    h1 = _student_headers(app, "stu-r11-1")
    h3 = _student_headers(app, "stu-r11-3")

    grp_id = client.post(
        "/api/v1/learning-groups",
        json={"name": "Class 8 Math Circle", "subject": "Mathematics", "lesson_id": 1},
        headers=h1,
    ).get_json()["group"]["id"]

    add_ok = client.post(
        f"/api/v1/learning-groups/{grp_id}/members",
        json={"student_id": "stu-r11-2", "role": "member"},
        headers=h1,
    )
    assert add_ok.status_code == 201

    # Duplicate active member rejected
    dup_add = client.post(
        f"/api/v1/learning-groups/{grp_id}/members",
        json={"student_id": "stu-r11-2", "role": "member"},
        headers=h1,
    )
    assert dup_add.status_code == 409

    # Non-member Student 3 cannot inspect group or history
    assert client.get(f"/api/v1/learning-groups/{grp_id}", headers=h3).status_code == 403
    assert client.get(f"/api/v1/learning-groups/{grp_id}/history", headers=h3).status_code == 403

    # Owner promotes Student 2 -> facilitator, then removes
    role_upd = client.patch(
        f"/api/v1/learning-groups/{grp_id}/members/stu-r11-2/role",
        json={"role": "facilitator"},
        headers=h1,
    )
    assert role_upd.status_code == 200
    assert role_upd.get_json()["member"]["role"] == "facilitator"

    rem = client.delete(f"/api/v1/learning-groups/{grp_id}/members/stu-r11-2", headers=h1)
    assert rem.status_code == 200
    assert rem.get_json()["membership"]["status"] == "removed"

    hist = client.get(f"/api/v1/learning-groups/{grp_id}/history", headers=h1)
    assert hist.status_code == 200
    assert hist.get_json()["count"] >= 4


def test_peer_teaching_and_socratic_discussion_workflows(app_and_client):
    app, client = app_and_client
    h1 = _student_headers(app, "stu-r11-1")
    h2 = _student_headers(app, "stu-r11-2")
    h3 = _student_headers(app, "stu-r11-3")
    internal = _internal_headers(app)

    pt_body = {
        "teacher_student_id": "stu-r11-1",
        "learner_student_id": "stu-r11-2",
        "lesson_id": 1,
        "topic": "Linear Equations",
        "idempotency_key": "pt-idem-1",
    }
    pt1 = client.post("/api/v1/peer-teaching/sessions", json=pt_body, headers=h1)
    assert pt1.status_code == 201
    assert pt1.get_json()["session"]["proves_mastery"] is False
    pt_id = pt1.get_json()["session"]["id"]

    pt_replay = client.post("/api/v1/peer-teaching/sessions", json=pt_body, headers=h1)
    assert pt_replay.status_code == 200
    assert pt_replay.get_json()["idempotent_replay"] is True

    assert client.patch(
        f"/api/v1/peer-teaching/sessions/{pt_id}",
        json={"status": "completed"},
        headers=h3,
    ).status_code == 403

    assert client.patch(
        f"/api/v1/peer-teaching/sessions/{pt_id}",
        json={"status": "completed", "feedback": {"helpful": True}},
        headers=h2,
    ).status_code == 200

    # Socratic discussion
    disc_id = client.post(
        "/api/v1/socratic-discussions",
        json={"title": "Exploring variables", "participants": ["stu-r11-2"], "lesson_id": 1},
        headers=h1,
    ).get_json()["discussion"]["id"]

    m1 = client.post(
        f"/api/v1/socratic-discussions/{disc_id}/messages",
        json={"content": "What does x represent?", "idempotency_key": "msg-idem-1"},
        headers=h1,
    )
    assert m1.status_code == 201
    msg_id = m1.get_json()["message"]["id"]

    m1_replay = client.post(
        f"/api/v1/socratic-discussions/{disc_id}/messages",
        json={"content": "What does x represent?", "idempotency_key": "msg-idem-1"},
        headers=h1,
    )
    assert m1_replay.status_code == 200
    assert m1_replay.get_json()["idempotent_replay"] is True

    # Non-participant Student 3 blocked
    assert client.get(f"/api/v1/socratic-discussions/{disc_id}/messages", headers=h3).status_code == 403

    # Moderation hides message
    mod = client.patch(
        f"/api/v1/socratic-discussions/messages/{msg_id}/moderation",
        json={"moderation_status": "hidden", "reason": "Off-topic"},
        headers=internal,
    )
    assert mod.status_code == 200
    msgs = client.get(f"/api/v1/socratic-discussions/{disc_id}/messages", headers=h2).get_json()["messages"]
    assert len(msgs) == 0

    # Close discussion prevents new posts
    assert client.post(f"/api/v1/socratic-discussions/{disc_id}/close", headers=h1).status_code == 200
    assert (
        client.post(
            f"/api/v1/socratic-discussions/{disc_id}/messages",
            json={"content": "Late message"},
            headers=h2,
        ).status_code
        == 409
    )


def test_ai_curriculum_and_learning_pattern_contracts_and_isolation(app_and_client):
    app, client = app_and_client
    h2 = _student_headers(app, "stu-r11-2")
    internal = _internal_headers(app)

    curr = client.get("/api/v1/students/stu-r11-1/curriculum-evidence?subject=Mathematics", headers=internal)
    assert curr.status_code == 200
    assert curr.get_json()["curriculum"]["total_lessons"] == 1

    patt = client.get("/api/v1/students/stu-r11-1/learning-patterns/evidence", headers=internal)
    assert patt.status_code == 200
    assert patt.get_json()["data_contract"] == "learning_pattern_discovery_v1"

    assert client.get("/api/v1/students/stu-r11-1/curriculum-evidence", headers=h2).status_code == 403
    assert client.get("/api/v1/students/stu-r11-1/learning-patterns/evidence", headers=h2).status_code == 403
