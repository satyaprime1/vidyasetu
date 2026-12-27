"""Tests for Round 11 Collaborative Learning Lifecycle, Group Summary & Discussion Participants."""

from __future__ import annotations

import pytest

from app import create_app
from config import Config
from database import db_transaction, init_db
from services.auth_service import create_enrollment_token, enroll_with_token
from services.token_service import issue_token_pair


@pytest.fixture()
def app_and_client(tmp_path, monkeypatch):
    db_path = tmp_path / "test_round11_collab_life.db"
    monkeypatch.setattr(Config, "DATABASE_PATH", str(db_path))
    app = create_app(
        config_overrides={
            "TESTING": True,
            "DATABASE_PATH": str(db_path),
            "AUTH_REQUIRED": True,
            "INTERNAL_SERVICE_API_KEY": "round11-collab-key",
        }
    )
    init_db(str(db_path))
    with app.app_context():
        for sid in ("stu-c1", "stu-c2", "stu-c3"):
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


def test_group_activity_summary_and_lifecycle_restrictions(app_and_client):
    app, client = app_and_client
    h1 = _student_headers(app, "stu-c1")
    h2 = _student_headers(app, "stu-c2")
    h3 = _student_headers(app, "stu-c3")

    grp_id = client.post(
        "/api/v1/learning-groups",
        json={"name": "Physics Study Group", "subject": "Science"},
        headers=h1,
    ).get_json()["group"]["id"]
    client.post(
        f"/api/v1/learning-groups/{grp_id}/members",
        json={"student_id": "stu-c2", "role": "member"},
        headers=h1,
    )

    client.post(
        "/api/v1/peer-teaching/sessions",
        json={"group_id": grp_id, "teacher_student_id": "stu-c1", "learner_student_id": "stu-c2"},
        headers=h1,
    )
    disc_id = client.post(
        "/api/v1/socratic-discussions",
        json={"group_id": grp_id, "title": "Newton Laws", "participants": ["stu-c2"]},
        headers=h1,
    ).get_json()["discussion"]["id"]
    client.post(
        f"/api/v1/socratic-discussions/{disc_id}/messages",
        json={"content": "Why does inertia depend on mass?"},
        headers=h1,
    )

    # Non-member blocked from activity summary
    assert client.get(f"/api/v1/learning-groups/{grp_id}/activity-summary", headers=h3).status_code == 403

    # Member sees summary
    summary = client.get(f"/api/v1/learning-groups/{grp_id}/activity-summary", headers=h2)
    assert summary.status_code == 200
    s_data = summary.get_json()["summary"]
    assert s_data["active_members"] == 2
    assert s_data["peer_teaching_sessions"]["total"] == 1
    assert s_data["socratic_discussions"]["total"] == 1
    assert s_data["socratic_discussions"]["visible_messages"] == 1

    # Non-owner member cannot close group
    assert (
        client.patch(
            f"/api/v1/learning-groups/{grp_id}/status",
            json={"status": "closed"},
            headers=h2,
        ).status_code
        == 403
    )

    # Owner closes group -> new members, peer teaching, and discussions are blocked (409)
    closed = client.patch(
        f"/api/v1/learning-groups/{grp_id}/status",
        json={"status": "closed"},
        headers=h1,
    )
    assert closed.status_code == 200
    assert closed.get_json()["group"]["status"] == "closed"

    assert (
        client.post(
            f"/api/v1/learning-groups/{grp_id}/members",
            json={"student_id": "stu-c3"},
            headers=h1,
        ).status_code
        == 409
    )
    assert (
        client.post(
            "/api/v1/peer-teaching/sessions",
            json={"group_id": grp_id, "teacher_student_id": "stu-c1", "learner_student_id": "stu-c2"},
            headers=h1,
        ).status_code
        == 409
    )
    assert (
        client.post(
            "/api/v1/socratic-discussions",
            json={"group_id": grp_id, "title": "Late Discussion"},
            headers=h1,
        ).status_code
        == 409
    )


def test_add_discussion_participant_workflow(app_and_client):
    app, client = app_and_client
    h1 = _student_headers(app, "stu-c1")
    h2 = _student_headers(app, "stu-c2")
    h3 = _student_headers(app, "stu-c3")

    disc_id = client.post(
        "/api/v1/socratic-discussions",
        json={"title": "Energy Conservation"},
        headers=h1,
    ).get_json()["discussion"]["id"]

    # Non-creator cannot add participant
    assert (
        client.post(
            f"/api/v1/socratic-discussions/{disc_id}/participants",
            json={"student_id": "stu-c3"},
            headers=h2,
        ).status_code
        == 403
    )

    # Creator adds stu-c2 -> stu-c2 can now post
    add_ok = client.post(
        f"/api/v1/socratic-discussions/{disc_id}/participants",
        json={"student_id": "stu-c2", "role": "participant"},
        headers=h1,
    )
    assert add_ok.status_code == 201
    assert (
        client.post(
            f"/api/v1/socratic-discussions/{disc_id}/messages",
            json={"content": "Potential energy converts to kinetic energy."},
            headers=h2,
        ).status_code
        == 201
    )

    # Duplicate participant rejected (409)
    assert (
        client.post(
            f"/api/v1/socratic-discussions/{disc_id}/participants",
            json={"student_id": "stu-c2"},
            headers=h1,
        ).status_code
        == 409
    )

    # Closed discussion rejects new participants (409)
    client.post(f"/api/v1/socratic-discussions/{disc_id}/close", headers=h1)
    assert (
        client.post(
            f"/api/v1/socratic-discussions/{disc_id}/participants",
            json={"student_id": "stu-c3"},
            headers=h1,
        ).status_code
        == 409
    )
    assert h3 is not None
