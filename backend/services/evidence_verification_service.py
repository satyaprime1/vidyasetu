"""Learning Evidence Verification & Provenance Integrity Engine (Round 11)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from database import db_session, db_transaction

# Mapping from supported source table -> ownership column expression
EVIDENCE_SOURCE_OWNERSHIP = {
    "learning_progress": ("student_id = ?", lambda sid: (sid,)),
    "quiz_attempts": ("student_id = ?", lambda sid: (sid,)),
    "activity_events": ("student_id = ?", lambda sid: (sid,)),
    "study_sessions": ("student_id = ?", lambda sid: (sid,)),
    "learning_goal_milestones": ("student_id = ?", lambda sid: (sid,)),
    "notes": ("student_id = ?", lambda sid: (sid,)),
    "assessment_attempts": ("student_id = ?", lambda sid: (sid,)),
    "multimodal_activities": ("student_id = ?", lambda sid: (sid,)),
    "learning_journey_activities": ("student_id = ?", lambda sid: (sid,)),
    "peer_teaching_sessions": ("(teacher_student_id = ? OR learner_student_id = ?)", lambda sid: (sid, sid)),
    "socratic_discussion_messages": ("sender_id = ?", lambda sid: (sid,)),
    "competency_evidence": ("student_id = ?", lambda sid: (sid,)),
}


class EvidenceVerificationError(Exception):
    def __init__(self, message: str, status_code: int = 400, error_code: str = "VERIFICATION_ERROR") -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _load_json(raw: str | None, fallback: Any) -> Any:
    if not raw:
        return fallback
    try:
        return json.loads(raw)
    except (TypeError, ValueError):
        return fallback


def _parse_ref(ref: str) -> tuple[str, int] | None:
    if not isinstance(ref, str) or ":" not in ref:
        return None
    table_name, raw_id = ref.strip().split(":", 1)
    if table_name not in EVIDENCE_SOURCE_OWNERSHIP:
        return None
    try:
        record_id = int(raw_id)
    except ValueError:
        return None
    if record_id < 1:
        return None
    return table_name, record_id


def verify_evidence_references(student_id: str, evidence_refs: list[str], *, conn=None) -> dict[str, Any]:
    """Validate `<source_table>:<id>` references for existence and student ownership."""
    if not isinstance(evidence_refs, list):
        raise EvidenceVerificationError("Field 'evidence_refs' must be a list.", 400)

    def _run(db_conn) -> dict[str, Any]:
        valid_refs: list[str] = []
        missing_refs: list[str] = []
        ownership_mismatches: list[str] = []
        invalid_format_refs: list[str] = []
        seen: set[str] = set()
        duplicate_refs: list[str] = []

        for raw_ref in evidence_refs:
            if not isinstance(raw_ref, str):
                invalid_format_refs.append(str(raw_ref))
                continue
            ref = raw_ref.strip()
            if ref in seen:
                duplicate_refs.append(ref)
                continue
            seen.add(ref)

            parsed = _parse_ref(ref)
            if parsed is None:
                invalid_format_refs.append(ref)
                continue

            table_name, record_id = parsed
            exists_row = db_conn.execute(
                f"SELECT id FROM {table_name} WHERE id = ?",
                (record_id,),
            ).fetchone()
            if exists_row is None:
                missing_refs.append(ref)
                continue

            owner_clause, param_builder = EVIDENCE_SOURCE_OWNERSHIP[table_name]
            owned_row = db_conn.execute(
                f"SELECT id FROM {table_name} WHERE id = ? AND {owner_clause}",
                (record_id, *param_builder(student_id)),
            ).fetchone()
            if owned_row is None:
                ownership_mismatches.append(ref)
                continue

            valid_refs.append(ref)

        all_valid = not (missing_refs or ownership_mismatches or invalid_format_refs)
        return {
            "student_id": student_id,
            "all_valid": all_valid,
            "checked_count": len(evidence_refs),
            "valid_refs": valid_refs,
            "missing_refs": missing_refs,
            "ownership_mismatches": ownership_mismatches,
            "invalid_format_refs": invalid_format_refs,
            "duplicate_refs": duplicate_refs,
        }

    if conn is not None:
        return _run(conn)
    with db_session() as db_conn:
        return _run(db_conn)


def verify_competency_evidence_record(
    evidence_id: int,
    *,
    verification_status: str,
    verified_by: str,
    notes: str | None = None,
) -> dict[str, Any]:
    """Formally verify or reject a competency_evidence record (admin/internal only)."""
    if verification_status not in {"verified", "rejected"}:
        raise EvidenceVerificationError(
            "Field 'verification_status' must be 'verified' or 'rejected'.",
            400,
        )

    with db_transaction() as conn:
        row = conn.execute(
            "SELECT * FROM competency_evidence WHERE id = ?",
            (evidence_id,),
        ).fetchone()
        if row is None:
            raise EvidenceVerificationError(f"Competency evidence {evidence_id} not found.", 404)

        metadata = _load_json(row["metadata_json"], {})
        if notes:
            metadata["verification_notes"] = notes

        now = _utc_now()
        verified_at = now if verification_status == "verified" else None
        conn.execute(
            """
            UPDATE competency_evidence
            SET verification_status = ?, verified_by = ?, verified_at = ?, metadata_json = ?
            WHERE id = ?
            """,
            (
                verification_status,
                verified_by,
                verified_at,
                json.dumps(metadata, ensure_ascii=False, sort_keys=True),
                evidence_id,
            ),
        )
        updated = conn.execute("SELECT * FROM competency_evidence WHERE id = ?", (evidence_id,)).fetchone()
        return {
            "id": updated["id"],
            "evidence_uid": updated["evidence_uid"],
            "student_id": updated["student_id"],
            "competency_code": updated["competency_code"],
            "competency_name": updated["competency_name"],
            "source_module": updated["source_module"],
            "source_record_id": updated["source_record_id"],
            "assessment_id": updated["assessment_id"],
            "lesson_id": updated["lesson_id"],
            "verification_status": updated["verification_status"],
            "verified_by": updated["verified_by"],
            "verified_at": updated["verified_at"],
            "metadata": _load_json(updated["metadata_json"], {}),
            "recorded_at": updated["recorded_at"],
        }


def audit_student_evidence_integrity(student_id: str) -> dict[str, Any]:
    """Audit all competency_evidence and skill_passport_entries for a student."""
    with db_session() as conn:
        comp_rows = conn.execute(
            "SELECT * FROM competency_evidence WHERE student_id = ? ORDER BY id ASC",
            (student_id,),
        ).fetchall()
        passport_rows = conn.execute(
            "SELECT * FROM skill_passport_entries WHERE student_id = ? ORDER BY id ASC",
            (student_id,),
        ).fetchall()

        passport_issues: list[dict[str, Any]] = []
        for entry in passport_rows:
            refs = _load_json(entry["evidence_refs_json"], [])
            if refs:
                check = verify_evidence_references(student_id, refs, conn=conn)
                if not check["all_valid"]:
                    passport_issues.append(
                        {
                            "entry_id": entry["id"],
                            "competency_code": entry["competency_code"],
                            "verification_status": entry["verification_status"],
                            "missing_refs": check["missing_refs"],
                            "ownership_mismatches": check["ownership_mismatches"],
                            "invalid_format_refs": check["invalid_format_refs"],
                        }
                    )

        verified_comp = sum(1 for r in comp_rows if r["verification_status"] == "verified")
        pending_comp = sum(1 for r in comp_rows if r["verification_status"] in {"pending", "ai_inferred"})
        rejected_comp = sum(1 for r in comp_rows if r["verification_status"] == "rejected")

        return {
            "student_id": student_id,
            "audited_at": _utc_now(),
            "integrity_ok": len(passport_issues) == 0,
            "competency_summary": {
                "total": len(comp_rows),
                "verified": verified_comp,
                "pending_or_inferred": pending_comp,
                "rejected": rejected_comp,
            },
            "skill_passport_entry_count": len(passport_rows),
            "passport_reference_issues": passport_issues,
        }
