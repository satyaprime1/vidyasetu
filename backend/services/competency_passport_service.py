"""Competency Evidence, Student Skill Passport & AI Curriculum/Pattern Contracts (Round 11)."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any

from config import Config
from database import db_session, db_transaction
from services.evidence_verification_service import verify_evidence_references
from services.unified_evidence_service import query_unified_learning_evidence

COMPETENCY_VERIFICATION_STATUSES = frozenset({"pending", "verified", "rejected", "ai_inferred"})
PASSPORT_CLAIM_TYPES = frozenset(
    {
        "backend_evidence",
        "authorised_competency_assessment",
        "ai_inferred_competency",
        "verified_achievement",
    }
)
PASSPORT_VERIFICATION_STATUSES = frozenset({"unverified", "pending_verification", "verified", "revoked"})


class CompetencyPassportError(Exception):
    def __init__(self, message: str, status_code: int = 400, error_code: str = "COMPETENCY_ERROR") -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _dump_json(value: Any, default: str = "{}") -> str:
    return json.dumps(value if value is not None else json.loads(default), ensure_ascii=False, sort_keys=True)


def _load_json(raw: str | None, fallback: Any) -> Any:
    if not raw:
        return fallback
    try:
        return json.loads(raw)
    except (TypeError, ValueError):
        return fallback


def _serialize_competency_evidence(row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "evidence_uid": row["evidence_uid"],
        "student_id": row["student_id"],
        "competency_code": row["competency_code"],
        "competency_name": row["competency_name"],
        "source_module": row["source_module"],
        "source_record_id": row["source_record_id"],
        "assessment_id": row["assessment_id"],
        "lesson_id": row["lesson_id"],
        "verification_status": row["verification_status"],
        "verified_by": row["verified_by"],
        "verified_at": row["verified_at"],
        "metadata": _load_json(row["metadata_json"], {}),
        "recorded_at": row["recorded_at"],
    }


def _serialize_passport_entry(row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "passport_id": row["passport_id"],
        "student_id": row["student_id"],
        "competency_code": row["competency_code"],
        "title": row["title"],
        "claim_type": row["claim_type"],
        "verification_status": row["verification_status"],
        "evidence_refs": _load_json(row["evidence_refs_json"], []),
        "source_module": row["source_module"],
        "source_record_id": row["source_record_id"],
        "verified_by": row["verified_by"],
        "verified_at": row["verified_at"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def record_competency_evidence(student_id: str, payload: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    for field in ("competency_code", "competency_name", "source_module", "source_record_id"):
        val = payload.get(field)
        if not isinstance(val, str) or not val.strip():
            raise CompetencyPassportError(f"Field '{field}' must be a non-empty string.", 400)

    verification_status = payload.get("verification_status", "pending")
    if verification_status not in COMPETENCY_VERIFICATION_STATUSES:
        raise CompetencyPassportError(
            f"Field 'verification_status' must be one of {sorted(COMPETENCY_VERIFICATION_STATUSES)}.",
            400,
        )

    metadata = payload.get("metadata", {})
    if not isinstance(metadata, dict):
        raise CompetencyPassportError("Field 'metadata' must be a JSON object.", 400)

    comp_code = payload["competency_code"].strip()
    src_mod = payload["source_module"].strip()
    src_id = str(payload["source_record_id"]).strip()

    with db_transaction() as conn:
        existing = conn.execute(
            """
            SELECT * FROM competency_evidence
            WHERE student_id = ? AND competency_code = ? AND source_module = ? AND source_record_id = ?
            """,
            (student_id, comp_code, src_mod, src_id),
        ).fetchone()
        if existing is not None:
            return _serialize_competency_evidence(existing), True

        assessment_id = payload.get("assessment_id")
        if assessment_id is not None:
            if conn.execute("SELECT id FROM assessments WHERE id = ?", (assessment_id,)).fetchone() is None:
                raise CompetencyPassportError(f"Referenced assessment {assessment_id} not found.", 404)

        lesson_id = payload.get("lesson_id")
        if lesson_id is not None:
            if conn.execute("SELECT id FROM lessons WHERE id = ?", (lesson_id,)).fetchone() is None:
                raise CompetencyPassportError(f"Referenced lesson {lesson_id} not found.", 404)

        now = _utc_now()
        verified_at = now if verification_status == "verified" else None
        cursor = conn.execute(
            """
            INSERT INTO competency_evidence (
                evidence_uid, student_id, competency_code, competency_name,
                source_module, source_record_id, assessment_id, lesson_id,
                verification_status, verified_by, verified_at, metadata_json, recorded_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                f"cev-{uuid.uuid4().hex[:12]}",
                student_id,
                comp_code,
                payload["competency_name"].strip(),
                src_mod,
                src_id,
                assessment_id,
                lesson_id,
                verification_status,
                payload.get("verified_by"),
                verified_at,
                _dump_json(metadata),
                now,
            ),
        )
        row = conn.execute("SELECT * FROM competency_evidence WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return _serialize_competency_evidence(row), False


def list_competency_evidence(
    student_id: str,
    competency_code: str | None = None,
    verification_status: str | None = None,
) -> list[dict[str, Any]]:
    if verification_status is not None and verification_status not in COMPETENCY_VERIFICATION_STATUSES:
        raise CompetencyPassportError(
            f"Invalid verification_status '{verification_status}'.",
            400,
        )

    clauses = ["student_id = ?"]
    params: list[Any] = [student_id]
    if competency_code:
        clauses.append("competency_code = ?")
        params.append(competency_code)
    if verification_status:
        clauses.append("verification_status = ?")
        params.append(verification_status)

    with db_session() as conn:
        rows = conn.execute(
            f"""
            SELECT * FROM competency_evidence
            WHERE {' AND '.join(clauses)}
            ORDER BY recorded_at DESC, id DESC
            """,
            tuple(params),
        ).fetchall()
        return [_serialize_competency_evidence(r) for r in rows]


def _get_or_create_passport(conn, student_id: str, actor_id: str = "system"):
    row = conn.execute("SELECT * FROM skill_passports WHERE student_id = ?", (student_id,)).fetchone()
    if row is not None:
        return row
    now = _utc_now()
    cursor = conn.execute(
        """
        INSERT INTO skill_passports (student_id, passport_code, summary_json, version, created_at, updated_at)
        VALUES (?, ?, '{}', 1, ?, ?)
        """,
        (student_id, f"pass-{uuid.uuid4().hex[:12]}", now, now),
    )
    passport_id = int(cursor.lastrowid)
    conn.execute(
        """
        INSERT INTO skill_passport_history (
            passport_id, student_id, version, event_type, entry_id, details_json, actor_id, created_at
        )
        VALUES (?, ?, 1, 'passport_created', NULL, '{}', ?, ?)
        """,
        (passport_id, student_id, actor_id, now),
    )
    return conn.execute("SELECT * FROM skill_passports WHERE id = ?", (passport_id,)).fetchone()


def get_student_skill_passport(student_id: str) -> dict[str, Any]:
    with db_transaction() as conn:
        passport = _get_or_create_passport(conn, student_id)
        entries = conn.execute(
            """
            SELECT * FROM skill_passport_entries
            WHERE passport_id = ?
            ORDER BY updated_at DESC, id DESC
            """,
            (passport["id"],),
        ).fetchall()
        history = conn.execute(
            """
            SELECT * FROM skill_passport_history
            WHERE passport_id = ?
            ORDER BY version DESC, id DESC
            LIMIT 25
            """,
            (passport["id"],),
        ).fetchall()

        serialized_entries = [_serialize_passport_entry(e) for e in entries]
        return {
            "id": passport["id"],
            "student_id": passport["student_id"],
            "passport_code": passport["passport_code"],
            "version": passport["version"],
            "summary": _load_json(passport["summary_json"], {}),
            "verified_achievements": [
                e for e in serialized_entries if e["verification_status"] == "verified"
            ],
            "ai_inferred_competencies": [
                e for e in serialized_entries if e["claim_type"] == "ai_inferred_competency"
            ],
            "entries": serialized_entries,
            "history": [
                {
                    "id": h["id"],
                    "version": h["version"],
                    "event_type": h["event_type"],
                    "entry_id": h["entry_id"],
                    "details": _load_json(h["details_json"], {}),
                    "actor_id": h["actor_id"],
                    "created_at": h["created_at"],
                }
                for h in history
            ],
            "created_at": passport["created_at"],
            "updated_at": passport["updated_at"],
        }


def upsert_skill_passport_entry(
    student_id: str,
    payload: dict[str, Any],
    *,
    actor_id: str = "system",
    is_authorised_verifier: bool = False,
) -> dict[str, Any]:
    competency_code = payload.get("competency_code")
    title = payload.get("title")
    if not isinstance(competency_code, str) or not competency_code.strip():
        raise CompetencyPassportError("Field 'competency_code' must be a non-empty string.", 400)
    if not isinstance(title, str) or not title.strip():
        raise CompetencyPassportError("Field 'title' must be a non-empty string.", 400)

    claim_type = payload.get("claim_type", "backend_evidence")
    if claim_type not in PASSPORT_CLAIM_TYPES:
        raise CompetencyPassportError(
            f"Field 'claim_type' must be one of {sorted(PASSPORT_CLAIM_TYPES)}.",
            400,
        )

    verification_status = payload.get(
        "verification_status",
        "unverified" if claim_type == "ai_inferred_competency" else "pending_verification",
    )
    if verification_status not in PASSPORT_VERIFICATION_STATUSES:
        raise CompetencyPassportError(
            f"Field 'verification_status' must be one of {sorted(PASSPORT_VERIFICATION_STATUSES)}.",
            400,
        )

    # Enforce strict rule: AI-inferred competencies cannot be marked verified without formal verification
    if claim_type == "ai_inferred_competency" and verification_status == "verified" and not is_authorised_verifier:
        raise CompetencyPassportError(
            "AI-inferred competencies cannot be marked 'verified' without an authorised verification step.",
            403,
            error_code="VERIFICATION_REQUIRED",
        )
    if verification_status == "verified" and not is_authorised_verifier:
        raise CompetencyPassportError(
            "Only authorised verifiers or internal verification services can mark passport entries as 'verified'.",
            403,
            error_code="FORBIDDEN",
        )

    evidence_refs = payload.get("evidence_refs", [])
    if not isinstance(evidence_refs, list):
        raise CompetencyPassportError("Field 'evidence_refs' must be a list.", 400)

    with db_transaction() as conn:
        if verification_status == "verified" and evidence_refs:
            ref_check = verify_evidence_references(student_id, evidence_refs, conn=conn)
            if not ref_check["all_valid"]:
                raise CompetencyPassportError(
                    "Cannot mark Skill Passport entry as 'verified' with missing, invalid, or mismatched evidence_refs.",
                    400,
                    error_code="INVALID_EVIDENCE_REFERENCES",
                )
        passport = _get_or_create_passport(conn, student_id, actor_id=actor_id)
        now = _utc_now()
        new_version = int(passport["version"]) + 1
        verified_at = now if verification_status == "verified" else None
        verified_by = payload.get("verified_by") or (actor_id if verification_status == "verified" else None)

        existing = conn.execute(
            """
            SELECT * FROM skill_passport_entries
            WHERE passport_id = ? AND competency_code = ? AND claim_type = ?
            """,
            (passport["id"], competency_code.strip(), claim_type),
        ).fetchone()

        if existing is not None:
            entry_id = int(existing["id"])
            conn.execute(
                """
                UPDATE skill_passport_entries
                SET title = ?, verification_status = ?, evidence_refs_json = ?,
                    source_module = ?, source_record_id = ?, verified_by = ?,
                    verified_at = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    title.strip(),
                    verification_status,
                    _dump_json(evidence_refs, "[]"),
                    payload.get("source_module", existing["source_module"]),
                    payload.get("source_record_id", existing["source_record_id"]),
                    verified_by,
                    verified_at,
                    now,
                    entry_id,
                ),
            )
            event_type = "entry_updated"
        else:
            cursor = conn.execute(
                """
                INSERT INTO skill_passport_entries (
                    passport_id, student_id, competency_code, title, claim_type,
                    verification_status, evidence_refs_json, source_module,
                    source_record_id, verified_by, verified_at, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    passport["id"],
                    student_id,
                    competency_code.strip(),
                    title.strip(),
                    claim_type,
                    verification_status,
                    _dump_json(evidence_refs, "[]"),
                    payload.get("source_module"),
                    payload.get("source_record_id"),
                    verified_by,
                    verified_at,
                    now,
                    now,
                ),
            )
            entry_id = int(cursor.lastrowid)
            event_type = "entry_added"

        conn.execute(
            "UPDATE skill_passports SET version = ?, updated_at = ? WHERE id = ?",
            (new_version, now, passport["id"]),
        )
        conn.execute(
            """
            INSERT INTO skill_passport_history (
                passport_id, student_id, version, event_type, entry_id, details_json, actor_id, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                passport["id"],
                student_id,
                new_version,
                event_type,
                entry_id,
                _dump_json({"competency_code": competency_code.strip(), "claim_type": claim_type, "verification_status": verification_status}),
                actor_id,
                now,
            ),
        )
        row = conn.execute("SELECT * FROM skill_passport_entries WHERE id = ?", (entry_id,)).fetchone()
        return _serialize_passport_entry(row)


def get_curriculum_intelligence_context(
    student_id: str,
    *,
    subject: str | None = None,
    grade: str | None = None,
    page: int = 1,
    limit: int = 20,
) -> dict[str, Any]:
    """Approved curriculum + verified student evidence contract for AI Curriculum Intelligence."""
    clauses = ["1=1"]
    params: list[Any] = []
    if subject:
        clauses.append("LOWER(subject) = LOWER(?)")
        params.append(subject)
    if grade:
        clauses.append("LOWER(grade) = LOWER(?)")
        params.append(grade)

    offset = (page - 1) * limit
    with db_session() as conn:
        total_lessons = conn.execute(
            f"SELECT COUNT(*) AS cnt FROM lessons WHERE {' AND '.join(clauses)}",
            tuple(params),
        ).fetchone()["cnt"]
        lesson_rows = conn.execute(
            f"""
            SELECT id, lesson_code, subject, grade, title, telugu_title, summary, version, updated_at
            FROM lessons
            WHERE {' AND '.join(clauses)}
            ORDER BY subject ASC, id ASC
            LIMIT ? OFFSET ?
            """,
            tuple(params) + (limit, offset),
        ).fetchall()

    evidence = query_unified_learning_evidence(
        student_id,
        db_path=Config.DATABASE_PATH,
        page=1,
        limit=50,
        subject=subject,
    )
    competencies = list_competency_evidence(student_id)
    return {
        "student_id": student_id,
        "curriculum": {
            "total_lessons": int(total_lessons),
            "page": page,
            "limit": limit,
            "lessons": [dict(r) for r in lesson_rows],
        },
        "learning_evidence": evidence["evidence"],
        "competency_evidence": competencies,
    }


def get_learning_pattern_evidence(
    student_id: str,
    *,
    page: int = 1,
    limit: int = 50,
    start_date: str | None = None,
    end_date: str | None = None,
    subject: str | None = None,
) -> dict[str, Any]:
    """Structured multi-source evidence feed for Satya's AI Learning Pattern Discovery."""
    res = query_unified_learning_evidence(
        student_id,
        db_path=Config.DATABASE_PATH,
        page=page,
        limit=limit,
        subject=subject,
        start_date=start_date,
        end_date=end_date,
        include_recommendations=False,
    )
    return {
        "student_id": student_id,
        "data_contract": "learning_pattern_discovery_v1",
        "pagination": res["pagination"],
        "evidence": res["evidence"],
    }


def get_skill_passport_history(
    student_id: str,
    *,
    page: int = 1,
    limit: int = 20,
) -> dict[str, Any]:
    """Retrieve paginated Skill Passport version history for a student."""
    offset = (page - 1) * limit
    with db_transaction() as conn:
        passport = _get_or_create_passport(conn, student_id)
        total = conn.execute(
            "SELECT COUNT(*) AS cnt FROM skill_passport_history WHERE passport_id = ?",
            (passport["id"],),
        ).fetchone()["cnt"]
        rows = conn.execute(
            """
            SELECT * FROM skill_passport_history
            WHERE passport_id = ?
            ORDER BY version DESC, id DESC
            LIMIT ? OFFSET ?
            """,
            (passport["id"], limit, offset),
        ).fetchall()

    total_records = int(total)
    total_pages = (total_records + limit - 1) // limit if total_records > 0 else 0
    return {
        "student_id": student_id,
        "passport_code": passport["passport_code"],
        "current_version": passport["version"],
        "pagination": {
            "current_page": page,
            "page_size": limit,
            "total_records": total_records,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_previous": page > 1 and total_pages > 0,
        },
        "history": [
            {
                "id": r["id"],
                "version": r["version"],
                "event_type": r["event_type"],
                "entry_id": r["entry_id"],
                "details": _load_json(r["details_json"], {}),
                "actor_id": r["actor_id"],
                "created_at": r["created_at"],
            }
            for r in rows
        ],
    }
