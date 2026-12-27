"""Multi-turn Oral Viva session manager tracking conceptual mastery."""

from __future__ import annotations

from typing import Any

from ai.oral_assessment.oral_viva_engine import conduct_oral_viva_turn

_TOPIC_VIVA_QUESTIONS: dict[str, tuple[dict[str, Any], ...]] = {
    "Electric Current": (
        {
            "question": "What is electric current?",
            "expected_concepts": ["flow", "electric charge", "closed circuit"],
        },
        {
            "question": "How does resistance affect electric current when voltage stays constant?",
            "expected_concepts": ["opposes", "current", "decreases"],
        },
        {
            "question": "Give one safe everyday example of a battery-powered circuit.",
            "expected_concepts": ["battery", "switch", "torch"],
        },
    ),
    "Photosynthesis": (
        {
            "question": "What do green plants need for photosynthesis?",
            "expected_concepts": ["sunlight", "carbon dioxide", "water"],
        },
        {
            "question": "Which gas is released during photosynthesis?",
            "expected_concepts": ["oxygen"],
        },
    ),
}


class OralVivaSession:
    """Tracks multi-question oral viva turns and produces an overall conceptual summary."""

    def __init__(self, *, topic: str, language: str = "en") -> None:
        self.topic = topic
        self.language = language
        self.questions = list(_TOPIC_VIVA_QUESTIONS.get(topic, ()))
        self.turns: list[dict[str, Any]] = []

    def next_question(self) -> dict[str, Any] | None:
        idx = len(self.turns)
        if idx >= len(self.questions):
            return None
        return {"question_index": idx + 1, "total_questions": len(self.questions), **self.questions[idx]}

    def submit_turn(
        self,
        *,
        transcript_text: str | None = None,
        audio_payload: Any = None,
        offline_mode: bool = True,
        transcriber: Any = None,
    ) -> dict[str, Any]:
        q_spec = self.next_question()
        if q_spec is None:
            return {"ok": False, "status": "session_complete"}

        result = conduct_oral_viva_turn(
            viva_question=q_spec["question"],
            expected_concepts=q_spec["expected_concepts"],
            transcript_text=transcript_text,
            audio_payload=audio_payload,
            language=self.language,
            offline_mode=offline_mode,
            transcriber=transcriber,
        )
        if result.get("ok"):
            self.turns.append(result)
        return result

    def build_summary(self) -> dict[str, Any]:
        total_score = sum(float(t["evaluation"]["marks_awarded"] or 0.0) for t in self.turns)
        max_score = sum(float(t["evaluation"]["max_marks"] or 0.0) for t in self.turns)
        missing = sorted({c for t in self.turns for c in t.get("missing_concepts", [])})
        return {
            "topic": self.topic,
            "language": self.language,
            "completed_turns": len(self.turns),
            "total_questions": len(self.questions),
            "total_score": round(total_score, 1),
            "max_score": round(max_score, 1),
            "percentage": round((total_score / max_score) * 100.0, 1) if max_score else 0.0,
            "missing_concepts": missing,
        }
