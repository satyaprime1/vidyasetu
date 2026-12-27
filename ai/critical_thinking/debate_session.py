"""Multi-turn Socratic Debate Session tracking reasoning progression."""

from __future__ import annotations

from typing import Any

from ai.critical_thinking.argument_analyzer import evaluate_student_argument
from ai.critical_thinking.debate_generator import generate_discussion_prompt


class SocraticDebateSession:
    """Manages multi-turn Socratic discussion and tracks reasoning improvement."""

    def __init__(
        self,
        *,
        topic: str,
        reference_evidence: list[str] | None = None,
        language: str = "en",
    ) -> None:
        self.topic = topic
        self.reference_evidence = reference_evidence or []
        self.language = language
        self.prompt_info = generate_discussion_prompt(topic, language=language)
        self.turns: list[dict[str, Any]] = []

    def submit_argument(self, student_argument: str) -> dict[str, Any]:
        """Evaluate an argument turn and issue a counterexample or Socratic follow-up."""
        eval_res = evaluate_student_argument(
            topic=self.topic,
            student_argument=student_argument,
            reference_evidence=self.reference_evidence,
            language=self.language,
        )
        turn_idx = len(self.turns) + 1
        counterexample = self.prompt_info["counterexample_prompt"] if turn_idx == 1 else None
        record = {
            "turn": turn_idx,
            "evaluation": eval_res,
            "counterexample_prompt": counterexample,
        }
        self.turns.append(record)
        return record

    def build_summary(self) -> dict[str, Any]:
        """Summarize reasoning growth across debate turns."""
        scored = [
            float(t["evaluation"]["reasoning_score"])
            for t in self.turns
            if t["evaluation"].get("reasoning_score") is not None
        ]
        if not scored:
            return {
                "topic": self.topic,
                "turn_count": len(self.turns),
                "status": "insufficient_evidence",
                "average_reasoning_score": None,
                "reasoning_improved": False,
            }

        improved = len(scored) >= 2 and scored[-1] > scored[0]
        return {
            "topic": self.topic,
            "language": self.language,
            "turn_count": len(self.turns),
            "status": "evaluated",
            "initial_score": scored[0],
            "final_score": scored[-1],
            "average_reasoning_score": round(sum(scored) / len(scored), 2),
            "reasoning_improved": improved,
            "opinion_neutral_scoring": True,
            "gemini_called": False,
        }
