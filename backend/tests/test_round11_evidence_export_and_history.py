"""Tests for Round 11 Unified Evidence Summary, Export & Skill Passport History."""

from __future__ import annotations

import pytest

from app import create_app
from config import Config
from database import db_transaction, init_db
from services.auth_service import create_enrollment_token, enroll_with_token
from services.token_service import issue_token_pair


@pytest.fixture()
def app_and_client(tmp_path, monkeypatch):
    db_path = tmp_path / "test_round11_export.db"
    monkeypatch.setattr(Config, "DATABASE_PATH", str(db_path))
    app = create_app(
        config_overrides={
            "TESTING": True,
            "DATABASE_PATH": str(db_path),
            "AUTH_REQUIRED": True,
            "INTERNAL_SERVICE_API_KEY": "round11-export-key",
        }
    )
    init_db(str(db_path))
    with app.app_context():
        with db_transaction() as conn:
            conn.execute(
                """
                INSERT INTO lessons (lesson_code, subject, grade, title, content_en)
                VALUES ('L-E1', 'Mathematics', 'Class 8', '=Formula Injection Lesson', 'Content')
                """
            )
            conn.execute(
                """
                INSERT INTO notes (student_id, lesson_id, title, body, language, sync_event_id)
                VALUES ('stu-e1', 1, '+SUM(A1:A2)', 'Note body', 'en', 'note-exp-1')
                """
            )
        for sid in ("stu-e1", "stu-e2"):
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


def test_unified_evidence_summary_and_export_json_csv(app_and_client):
    app, client = app_and_client
    h1 = _student_headers(app, "stu-e1")
    h2 = _student_headers(app, "stu-e2")
    internal = _internal_headers(app)

    client.post(
        "/api/v1/students/stu-e1/competencies/evidence",
        json={
            "competency_code": "MATH.01",
            "competency_name": "Algebra",
            "source_module": "notes",
            "source_record_id": "1",
            "lesson_id": 1,
            "verification_status": "verified",
        },
        headers=internal,
    )

    # Summary
    sum_resp = client.get("/api/v1/students/stu-e1/unified-evidence/summary", headers=h1)
    assert sum_resp.status_code == 200
    summary = sum_resp.get_json()["summary"]
    assert summary["total_records"] == 2
    assert summary["by_evidence_type"]["student_note"] == 1
    assert summary["by_evidence_type"]["competency_evidence"] == 1

    # JSON export
    json_exp = client.get("/api/v1/students/stu-e1/unified-evidence/export?format=json", headers=h1)
    assert json_exp.status_code == 200
    assert json_exp.get_json()["total_records"] == 2

    # CSV export with formula injection sanitization
    csv_exp = client.get("/api/v1/students/stu-e1/unified-evidence/export?format=csv", headers=h1)
    assert csv_exp.status_code == 200
    assert "text/csv" in csv_exp.headers["Content-Type"]
    csv_text = csv_exp.get_data(as_text=True)
    assert "'=Formula Injection Lesson" in csv_text

    # Invalid format rejected
    assert client.get("/api/v1/students/stu-e1/unified-evidence/export?format=xml", headers=h1).status_code == 400

    # Cross-student isolation
    assert client.get("/api/v1/students/stu-e1/unified-evidence/summary", headers=h2).status_code == 403
    assert client.get("/api/v1/students/stu-e1/unified-evidence/export", headers=h2).status_code == 403


def test_skill_passport_paginated_history(app_and_client):
    app, client = app_and_client
    h1 = _student_headers(app, "stu-e1")
    h2 = _student_headers(app, "stu-e2")
    internal = _internal_headers(app)

    for idx in range(3):
        client.post(
            "/api/v1/students/stu-e1/skill-passport",
            json={
                "competency_code": f"MATH.{idx:02d}",
                "title": f"Skill {idx}",
                "claim_type": "verified_achievement",
                "verification_status": "verified",
            },
            headers=internal,
        )

    p1 = client.get("/api/v1/students/stu-e1/skill-passport/history?page=1&limit=2", headers=h1)
    assert p1.status_code == 200
    d1 = p1.get_json()
    assert d1["pagination"]["total_records"] == 4  # created + 3 entries
    assert d1["pagination"]["has_next"] is True
    assert len(d1["history"]) == 2

    p2 = client.get("/api/v1/students/stu-e1/skill-passport/history?page=2&limit=2", headers=h1)
    assert p2.status_code == 200
    assert len(p2.get_json()["history"]) == 2

    assert client.get("/api/v1/students/stu-e1/skill-passport/history", headers=h2).status_code == 403
