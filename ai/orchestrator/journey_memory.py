"""Feature H — Learning Journey Memory Interface for VidyaSetu Round 10.

Note: Does not implement backend database schemas or storage services.
Provides an application-facing in-memory/serializable state interface
ready to persist through Boga Sai Charan's backend storage contracts.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any


class JourneyMemoryManager:
    """Tracks cross-session journeys, completed/interrupted activities, goals, and outcomes."""

    def __init__(
        self,
        initial_state: dict[str, Any] | None = None,
        *,
        retention_days: int = 180,
        privacy_opt_out: bool = False,
    ) -> None:
        self.retention_days = max(1, int(retention_days))
        self.privacy_opt_out = bool(privacy_opt_out)
        state = dict(initial_state or {})
        self.journeys: list[dict[str, Any]] = list(state.get("journeys", []))
        self.completed_activities: list[dict[str, Any]] = list(state.get("completed_activities", []))
        self.interrupted_activities: list[dict[str, Any]] = list(state.get("interrupted_activities", []))
        self.selected_goals: list[dict[str, Any]] = list(state.get("selected_goals", []))
        self.past_recommendations: list[dict[str, Any]] = list(state.get("past_recommendations", []))
        self.intervention_outcomes: list[dict[str, Any]] = list(state.get("intervention_outcomes", []))
        self.reassessment_results: list[dict[str, Any]] = list(state.get("reassessment_results", []))

    def _now_iso(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def register_journey(self, journey: dict[str, Any]) -> dict[str, Any]:
        """Store a journey while preventing duplicate active plans for the same objective."""
        if self.privacy_opt_out:
            return {"stored": False, "reason": "privacy_opt_out", "journey": journey}

        objective = str(journey.get("learning_objective") or "").strip().lower()
        target = str(journey.get("target_concept") or "").strip().lower()
        for existing in self.journeys:
            if existing.get("status", "active") == "active":
                if (
                    str(existing.get("learning_objective") or "").strip().lower() == objective
                    and str(existing.get("target_concept") or "").strip().lower() == target
                ):
                    return {"stored": False, "duplicate_prevented": True, "journey": existing}

        record = dict(journey)
        record.setdefault("status", "active")
        record.setdefault("created_at", self._now_iso())
        self.journeys.append(record)
        return {"stored": True, "duplicate_prevented": False, "journey": record}

    def record_interrupted_activity(self, journey_id: str, activity: dict[str, Any]) -> None:
        if self.privacy_opt_out:
            return
        self.interrupted_activities.append(
            {"journey_id": journey_id, "activity": activity, "interrupted_at": self._now_iso()}
        )

    def complete_activity(self, journey_id: str, step_number: int) -> bool:
        if self.privacy_opt_out:
            return False
        for j in self.journeys:
            if j.get("journey_id") == journey_id:
                for act in j.get("activities", []):
                    if act.get("step_number") == step_number:
                        act["status"] = "completed"
                        self.completed_activities.append(
                            {"journey_id": journey_id, "step_number": step_number, "completed_at": self._now_iso()}
                        )
                        if all(a.get("status") == "completed" for a in j.get("activities", [])):
                            j["status"] = "completed"
                        return True
        return False

    def resume_incomplete_journey(self, target_concept: str | None = None) -> dict[str, Any] | None:
        """Return the latest active/incomplete journey and its next pending step."""
        for j in reversed(self.journeys):
            if j.get("status", "active") != "active":
                continue
            if target_concept and j.get("target_concept") != target_concept:
                continue
            pending = [a for a in j.get("activities", []) if a.get("status") != "completed"]
            if pending:
                return {
                    "journey_id": j.get("journey_id"),
                    "learning_objective": j.get("learning_objective"),
                    "target_concept": j.get("target_concept"),
                    "next_pending_step": pending[0],
                    "remaining_steps": len(pending),
                    "journey": j,
                }
        return None

    def record_recommendation(self, rec: dict[str, Any]) -> None:
        if not self.privacy_opt_out:
            self.past_recommendations.append({"recorded_at": self._now_iso(), **rec})

    def record_intervention_outcome(self, outcome: dict[str, Any]) -> None:
        if not self.privacy_opt_out:
            self.intervention_outcomes.append({"recorded_at": self._now_iso(), **outcome})

    def record_reassessment(self, result: dict[str, Any]) -> None:
        if not self.privacy_opt_out:
            self.reassessment_results.append({"recorded_at": self._now_iso(), **result})

    def apply_retention_policy(self, reference_time: datetime | None = None) -> int:
        """Remove records older than retention_days; returns count of pruned journeys."""
        ref = reference_time or datetime.now(timezone.utc)
        cutoff = ref - timedelta(days=self.retention_days)
        kept: list[dict[str, Any]] = []
        pruned = 0
        for j in self.journeys:
            raw_ts = str(j.get("created_at") or "").replace("Z", "+00:00")
            try:
                dt = datetime.fromisoformat(raw_ts)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                if dt < cutoff:
                    pruned += 1
                    continue
            except ValueError:
                pass
            kept.append(j)
        self.journeys = kept
        return pruned

    def export_state(self) -> dict[str, Any]:
        """Serialize memory state for backend persistence via application interfaces."""
        return {
            "journeys": self.journeys,
            "completed_activities": self.completed_activities,
            "interrupted_activities": self.interrupted_activities,
            "selected_goals": self.selected_goals,
            "past_recommendations": self.past_recommendations,
            "intervention_outcomes": self.intervention_outcomes,
            "reassessment_results": self.reassessment_results,
        }
