"""Feature 3 — AI Teacher Feedback & Controlled Correction Memory."""

from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timezone
from typing import Any

VALID_REVIEW_STATUSES = {"pending", "approved", "rejected"}


class CorrectionMemoryStore:
    """Controlled correction-management store; only approved corrections are trusted."""

    def __init__(self, initial_records: list[dict[str, Any]] | None = None) -> None:
        self._records: list[dict[str, Any]] = list(initial_records or [])
        self._audit_log: list[dict[str, Any]] = []

    def _signature(self, lesson_ref: str, concept_ref: str, identified_error: str) -> str:
        raw = f"{lesson_ref.strip().lower()}::{concept_ref.strip().lower()}::{identified_error.strip().lower()}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

    def submit_correction(
        self,
        *,
        original_output: str,
        lesson_ref: str,
        concept_ref: str,
        identified_error: str,
        corrected_explanation: str,
        reviewer_ref: str,
        review_status: str = "pending",
        prompt_version: str = "v1",
        model_version: str = "local",
        timestamp: str | None = None,
    ) -> dict[str, Any]:
        """Validate and store a correction; reject arbitrary/empty submissions."""
        if not all(
            isinstance(x, str) and x.strip()
            for x in (original_output, lesson_ref, concept_ref, identified_error, corrected_explanation, reviewer_ref)
        ):
            raise ValueError("All correction fields and reviewer_ref must be non-empty strings.")

        status = review_status.strip().lower()
        if status not in VALID_REVIEW_STATUSES:
            raise ValueError(f"Unsupported review_status '{review_status}'.")

        sig = self._signature(lesson_ref, concept_ref, identified_error)
        for existing in self._records:
            if existing.get("signature") == sig and existing.get("corrected_explanation", "").strip() == corrected_explanation.strip():
                self._audit_log.append(
                    {"event": "duplicate_rejected", "signature": sig, "reviewer_ref": reviewer_ref}
                )
                return {"stored": False, "duplicate_detected": True, "record": existing}

        # Version bump if same concept+error has a newer corrected explanation
        same_sig = [r for r in self._records if r.get("signature") == sig]
        version = len(same_sig) + 1
        for prev in same_sig:
            prev["is_latest"] = False

        record = {
            "correction_id": f"corr-{uuid.uuid4().hex[:8]}",
            "signature": sig,
            "version": version,
            "is_latest": True,
            "original_output": original_output.strip(),
            "lesson_ref": lesson_ref.strip(),
            "concept_ref": concept_ref.strip(),
            "identified_error": identified_error.strip(),
            "corrected_explanation": corrected_explanation.strip(),
            "reviewer_ref": reviewer_ref.strip(),
            "review_status": status,
            "prompt_version": prompt_version,
            "model_version": model_version,
            "timestamp": timestamp or datetime.now(timezone.utc).isoformat(),
        }
        self._records.append(record)
        self._audit_log.append(
            {
                "event": "submitted",
                "correction_id": record["correction_id"],
                "review_status": status,
                "version": version,
                "reviewer_ref": reviewer_ref.strip(),
                "timestamp": record["timestamp"],
            }
        )
        return {"stored": True, "duplicate_detected": False, "record": record}

    def update_review_status(
        self,
        correction_id: str,
        *,
        new_status: str,
        reviewer_ref: str,
    ) -> dict[str, Any]:
        """Approve or reject a pending correction with audit trail."""
        status = new_status.strip().lower()
        if status not in VALID_REVIEW_STATUSES:
            raise ValueError(f"Unsupported review_status '{new_status}'.")
        if not reviewer_ref.strip():
            raise ValueError("reviewer_ref is required.")

        for rec in self._records:
            if rec.get("correction_id") == correction_id:
                rec["review_status"] = status
                rec["reviewed_by"] = reviewer_ref.strip()
                rec["reviewed_at"] = datetime.now(timezone.utc).isoformat()
                self._audit_log.append(
                    {
                        "event": f"status_changed_to_{status}",
                        "correction_id": correction_id,
                        "reviewer_ref": reviewer_ref.strip(),
                        "timestamp": rec["reviewed_at"],
                    }
                )
                return rec
        raise ValueError(f"Unknown correction_id '{correction_id}'.")

    def retrieve_approved_corrections(
        self,
        *,
        concept_ref: str | None = None,
        lesson_ref: str | None = None,
        latest_only: bool = True,
    ) -> list[dict[str, Any]]:
        """Retrieve ONLY reviewed & approved corrections (never unreviewed/rejected)."""
        matches: list[dict[str, Any]] = []
        for rec in self._records:
            if rec.get("review_status") != "approved":
                continue
            if latest_only and not rec.get("is_latest", True):
                continue
            if concept_ref and rec.get("concept_ref", "").lower() != concept_ref.strip().lower():
                continue
            if lesson_ref and rec.get("lesson_ref", "").lower() != lesson_ref.strip().lower():
                continue
            matches.append(rec)
        return matches

    def export_contract(self) -> dict[str, Any]:
        """Serializable contract for backend persistence without implementing DB schemas."""
        return {
            "total_records": len(self._records),
            "approved_count": sum(1 for r in self._records if r.get("review_status") == "approved"),
            "records": list(self._records),
            "audit_history": list(self._audit_log),
        }
