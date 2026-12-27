"""Stateful teaching-session manager for multi-stage interactive tutoring."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ai.tutor.guided_learning_engine import GuidedLearningEngine

TEACHING_STAGES = (
    "intro",
    "simple_explanation",
    "step_by_step",
    "example",
    "checkpoint",
    "verification",
)


@dataclass
class TeachingSession:
    """Tracks current topic, stage, previous explanation, and student checkpoints."""

    topic: str
    language: str = "te"
    subject: str | None = None
    lesson_id: str | None = None
    lesson_content: str | None = None
    stage_index: int = 0
    previous_explanation: str = ""
    student_responses: list[str] = field(default_factory=list)
    understanding_checkpoints: list[dict[str, Any]] = field(default_factory=list)

    @property
    def current_stage(self) -> str:
        return TEACHING_STAGES[min(self.stage_index, len(TEACHING_STAGES) - 1)]

    def advance_stage(self) -> str:
        if self.stage_index < len(TEACHING_STAGES) - 1:
            self.stage_index += 1
        return self.current_stage


_STRUGGLE_PHRASES = (
    "don't know",
    "do not know",
    "confused",
    "didn't understand",
    "did not understand",
    "not clear",
    "explain again",
    "easier",
    "అర్థం కాలేదు",
    "తెలియదు",
)


def _detect_student_struggle(student_input: str) -> bool:
    clean = (student_input or "").strip().lower()
    return any(phrase in clean for phrase in _STRUGGLE_PHRASES)


class InteractiveTeachingEngine:
    """Coordinates multi-stage interactive teaching without resending full history."""

    def __init__(self, guided_engine: GuidedLearningEngine | None = None) -> None:
        self.guided_engine = guided_engine or GuidedLearningEngine()

    def step(
        self,
        session: TeachingSession,
        *,
        student_input: str,
        student_struggling: bool = False,
        direct_answer_requested: bool = False,
        is_online: bool = True,
        downloaded_lessons: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Execute the current teaching stage and advance session state."""

        clean_input = (student_input or "").strip()
        if clean_input:
            session.student_responses.append(clean_input)

        inferred_struggle = student_struggling or _detect_student_struggle(clean_input)
        stage = session.current_stage
        compact_history = (
            [{"role": "assistant", "content": session.previous_explanation[:250]}]
            if session.previous_explanation
            else []
        )

        result = self.guided_engine.guide(
            question=clean_input or session.topic,
            language=session.language,
            socratic_mode=(stage in {"intro", "step_by_step", "checkpoint"} and not direct_answer_requested),
            direct_answer_requested=direct_answer_requested,
            student_struggling=inferred_struggle,
            adaptation_strategy="simplify" if inferred_struggle else "smaller_steps",
            lesson_id=session.lesson_id,
            lesson_content=session.lesson_content,
            subject=session.subject,
            conversation_history=compact_history,
            is_online=is_online,
            downloaded_lessons=downloaded_lessons,
        )

        understanding_verified = False
        if result.get("success"):
            session.previous_explanation = str(result.get("response") or "")
            if stage in {"checkpoint", "verification"} and not inferred_struggle and bool(clean_input):
                understanding_verified = True
                session.understanding_checkpoints.append(
                    {"stage": stage, "student_response": clean_input}
                )
            if not inferred_struggle:
                session.advance_stage()

        if inferred_struggle:
            next_activity = f"Review a simpler example of {session.topic} before moving forward."
        elif understanding_verified and session.current_stage == "verification":
            next_activity = f"Attempt a practice quiz on {session.topic}."
        else:
            next_activity = f"Continue to stage '{session.current_stage}' for {session.topic}."

        return {
            **result,
            "topic": session.topic,
            "teaching_stage": stage,
            "next_stage": session.current_stage,
            "understanding_verified": understanding_verified,
            "checkpoints_completed": len(session.understanding_checkpoints),
            "recommended_next_activity": next_activity,
        }
