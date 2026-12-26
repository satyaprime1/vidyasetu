"""Interactive guided learning engine with Socratic questioning and struggle adaptation."""

from __future__ import annotations

from typing import Any

from ai.assistant import VidyaSetuAssistant

ADAPTATION_STRATEGIES = {
    "simplify": "Break the concept into smaller, simpler Class 8 steps without technical jargon.",
    "another_example": "Give a completely new, relatable everyday example for a Class 8 student.",
    "smaller_steps": "Teach only Step 1 first and ask a quick check question before continuing.",
    "different_approach": "Use a visual analogy or comparison instead of a definition.",
    "telugu_switch": "Explain simply in Telugu while keeping key English terms in parentheses.",
}

_UNDERSTANDING_CHECKS = {
    "te": "మీరు దీన్ని అర్థం చేసుకున్నారా? మీ సొంత మాటల్లో ఒక చిన్న ఉదాహరణ చెప్పగలరా?",
    "en": "Quick check: Can you explain this idea in one simple sentence or give an example?",
    "bilingual": "చిన్న ప్రశ్న (Quick check): దీనికి ఒక ఉదాహరణ చెప్పగలరా?",
}


class GuidedLearningEngine:
    """Upgrades Q&A into step-by-step Socratic and adaptive tutoring."""

    def __init__(self, assistant: VidyaSetuAssistant | None = None) -> None:
        self.assistant = assistant or VidyaSetuAssistant()

    def guide(
        self,
        *,
        question: str,
        language: str = "te",
        socratic_mode: bool = True,
        direct_answer_requested: bool = False,
        student_struggling: bool = False,
        adaptation_strategy: str = "simplify",
        lesson_id: str | None = None,
        lesson_content: str | None = None,
        subject: str | None = None,
        chapter: str | None = None,
        conversation_history: list[dict[str, str]] | None = None,
        is_online: bool = True,
        downloaded_lessons: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Deliver guided, Socratic, or adapted tutoring grounded in lesson context."""

        clean_lang = (language or "te").strip().lower()
        if clean_lang not in {"te", "en", "bilingual"}:
            clean_lang = "en"

        extra_parts: list[str] = []
        if direct_answer_requested or not socratic_mode:
            mode = "explanation"
            extra_parts.append("Student requested a direct, clear explanation.")
        else:
            mode = "step_by_step"
            extra_parts.append(
                "Use Socratic teaching: explain only the first key step and ask 1 guiding question "
                "so the student discovers the final answer."
            )

        if student_struggling:
            strat = adaptation_strategy if adaptation_strategy in ADAPTATION_STRATEGIES else "simplify"
            extra_parts.append(f"Adaptation needed: {ADAPTATION_STRATEGIES[strat]}")
            if strat == "telugu_switch":
                clean_lang = "te"

        res = self.assistant.ask(
            question=question,
            language=clean_lang,
            response_type=mode,
            lesson_content=lesson_content,
            extra_context=" ".join(extra_parts),
            is_online=is_online,
            downloaded_lessons=downloaded_lessons,
            subject=subject,
            chapter=chapter,
            lesson_id=lesson_id,
            conversation_history=conversation_history,
        ).to_dict()

        if not res["success"]:
            return {
                **res,
                "teaching_mode": "socratic" if (socratic_mode and not direct_answer_requested) else "direct",
                "verification_question": None,
                "adapted": student_struggling,
            }

        return {
            **res,
            "teaching_mode": "socratic" if (socratic_mode and not direct_answer_requested) else "direct",
            "verification_question": _UNDERSTANDING_CHECKS[clean_lang],
            "adapted": student_struggling,
            "adaptation_strategy": adaptation_strategy if student_struggling else None,
        }
