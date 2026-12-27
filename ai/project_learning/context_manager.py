"""Project session context manager preserving continuity across mentoring turns."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ProjectSessionContext:
    """Tracks project stage, completed milestones, difficulties, and turn history."""

    project_id: str
    current_stage: str = "understand_problem"
    completed_milestones: list[str] = field(default_factory=list)
    reported_difficulties: list[str] = field(default_factory=list)
    selected_resources: list[str] = field(default_factory=list)
    student_responses: list[dict[str, str]] = field(default_factory=list)

    def record_turn(self, *, stage_id: str, student_response: str, difficulty: str | None = None) -> None:
        self.current_stage = stage_id
        if student_response.strip():
            self.student_responses.append({"stage_id": stage_id, "response": student_response.strip()})
        if difficulty and difficulty.strip():
            self.reported_difficulties.append(difficulty.strip())

    def mark_milestone_verified(self, stage_id: str) -> None:
        if stage_id not in self.completed_milestones:
            self.completed_milestones.append(stage_id)

    def to_summary(self) -> dict[str, Any]:
        return {
            "project_id": self.project_id,
            "current_stage": self.current_stage,
            "completed_milestones": list(self.completed_milestones),
            "reported_difficulties": list(self.reported_difficulties),
            "selected_resources": list(self.selected_resources),
            "turn_count": len(self.student_responses),
        }
