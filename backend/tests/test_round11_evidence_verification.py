"""Tests for Round 11 Learning Evidence Verification & Provenance Integrity Engine."""

from __future__ import annotations

import pytest

from app import create_app
from config import Config
from database import db_transaction, init_db
from services.auth_service import create_enrollment_token, enroll_with_token
from services.token_service import issue_token_pair


@pytest.fixture()
def app_and_client(tmp_path, monkeypatch):
    db_path = tmp_path / "test_round11_verify.db"
    monkeypatch.setattr(Config, "DATABASE_PATH", str(db_path))
    app = create_app(
        config_overrides={
            "TESTING": True,
            "DATABASE_PATH": str(db_path),
            "AUTH_REQUIRED": True,
            "INTERNAL_SERVICE_API_KEY": "round11-verify-key",
        }
    )
    init_db(str(db_path))
    with app.app_context():
        with db_transaction() as conn:
            conn.execute(
                """
                INSERT INTO lessons (lesson_code, subject, grade, title, content_en)
                VALUES ('L-V1', 'Science', 'Class 8', 'Force and Pressure', 'Content')
                """
            )
            conn.execute(
                """
                INSERT INTO notes (student_id, lesson_id, title, body, language, sync_event_id)
                VALUES ('stu-v1', 1, 'My Note', 'Force = mass * accel', 'en', 'note-sync-1')
                """
            )
            conn.execute(
                """
                INSERT INTO notes (student_id, lesson_id, title, body, language, sync_event_id)
                VALUES ('stu-v2', 1, 'Other Note', 'Private note', 'en', 'note-sync-2')
                """
            )
        for sid in ("stu-v1", "stu-v2"):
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


def test_verify_evidence_references_detects_missing_mismatched_and_invalid(app_and_client):
    app, client = app_and_client
    h1 = _student_headers(app, "stu-v1")

    resp = client.post(
        "/api/v1/students/stu-v1/evidence/verify-references",
        json={
            "evidence_refs": [
                "notes:1",        # valid & owned by stu-v1
                "notes:2",        # owned by stu-v2 -> mismatch
                "notes:999",      # missing
                "badref",         # invalid format
                "notes:1",        # duplicate
            ]
        },
        headers=h1,
    )
    assert resp.status_code == 200
    v = resp.get_json()["verification"]
    assert v["all_valid"] is False
    assert v["valid_refs"] == ["notes:1"]
    assert v["ownership_mismatches"] == ["notes:2"]
    assert v["missing_refs"] == ["notes:999"]
    assert v["invalid_format_refs"] == ["badref"]
    assert v["duplicate_refs"] == ["notes:1"]


def test_skill_passport_blocks_verified_status_with_invalid_evidence_refs(app_and_client):
    app, client = app_and_client
    internal = _internal_headers(app)

    # Attempt to verify passport entry with cross-student ref notes:2 -> rejected 400
    bad = client.post(
        "/api/v1/students/stu-v1/skill-passport",
        json={
            "competency_code": "SCI.01",
            "title": "Force Mastery",
            "claim_type": "verified_achievement",
            "verification_status": "verified",
            "evidence_refs": ["notes:2"],
        },
        headers=internal,
    )
    assert bad.status_code == 400

    # Valid owned ref notes:1 -> succeeds 200
    ok = client.post(
        "/api/v1/students/stu-v1/skill-passport",
        json={
            "competency_code": "SCI.01",
            "title": "Force Mastery",
            "claim_type": "verified_achievement",
            "verification_status": "verified",
            "evidence_refs": ["notes:1"],
        },
        headers=internal,
    )
    assert ok.status_code == 200
    assert ok.get_json()["entry"]["verification_status"] == "verified"


def test_competency_verification_endpoint_and_integrity_report(app_and_client):
    app, client = app_and_client
    h1 = _student_headers(app, "stu-v1")
    internal = _internal_headers(app)

    cev = client.post(
        "/api/v1/students/stu-v1/competencies/evidence",
        json={
            "competency_code": "SCI.02",
            "competency_name": "Pressure concepts",
            "source_module": "notes",
            "source_record_id": "1",
            "verification_status": "pending",
        },
        headers=internal,
    )
    assert cev.status_code == 201
    cev_id = cev.get_json()["competency_evidence"]["id"]

    # Student cannot verify competency evidence
    assert (
        client.patch(
            f"/api/v1/competencies/evidence/{cev_id}/verify",
            json={"verification_status": "verified"},
            headers=h1,
        ).status_code
        == 403
    )

    # Internal verifier succeeds
    ver = client.patch(
        f"/api/v1/competencies/evidence/{cev_id}/verify",
        json={"verification_status": "verified", "notes": "Confirmed by rubric"},
        headers=internal,
    )
    assert ver.status_code == 200
    assert ver.get_json()["competency_evidence"]["verification_status"] == "verified"

    report = client.get("/api/v1/students/stu-v1/evidence/integrity-report", headers=h1)
    assert report.status_code == 200
    ir = report.get_json()["integrity_report"]
    assert ir["integrity_ok"] is True
    assert ir["competency_summary"]["verified"] == 1
