"""Unified AI Learning Intelligence Engine: ASSESS -> ANALYSE -> IDENTIFY -> TEACH -> PRACTISE -> REASSESS -> IMPROVE."""

from __future__ import annotations

from typing import Any

from ai.assessment.question_selector import select_questions_for_learner
from ai.learning_intelligence.diagnostic_assessment import generate_diagnostic_assessment
from ai.learning_intelligence.learning_evaluator import measure_learning_improvement
from ai.misconceptions.corrective_explainer import (
    generate_corrective_explanation,
    verify_misconception_corrected,
)
from ai.misconceptions.misconception_detector import detect_misconceptions
from ai.personalisation.learning_path_generator import generate_learning_path
from ai.profiling.learner_profile import build_learner_profile
from ai.tutor.guided_learning_engine import GuidedLearningEngine


class LearningIntelligenceEngine:
    """Orchestrates VidyaSetu's end-to-end personalised learning intelligence loop."""

    def __init__(self, tutor: GuidedLearningEngine | None = None) -> None:
        self.tutor = tutor or GuidedLearningEngine()

    def run_diagnostic(
        self,
        lesson: dict[str, Any],
        *,
        previous_question_ids: list[str] | None = None,
        limit: int = 3,
    ) -> dict[str, Any]:
        return generate_diagnostic_assessment(
            lesson,
            previous_question_ids=previous_question_ids,
            limit=limit,
            assessment_mode=True,
        )

    def analyse_and_identify(
        self,
        *,
        progress_records: list[dict[str, Any]] | None = None,
        quiz_attempts: list[dict[str, Any]] | None = None,
        incorrect_attempts: list[dict[str, Any]] | None = None,
        student_text: str | None = None,
    ) -> dict[str, Any]:
        profile = build_learner_profile(progress_records, quiz_attempts)
        misconceptions = detect_misconceptions(
            student_text=student_text,
            incorrect_attempts=incorrect_attempts,
        )
        return {
            "learner_profile": profile,
            "identified_misconceptions": misconceptions,
        }

    def teach_concept(
        self,
        *,
        question: str,
        language: str = "te",
        lesson: dict[str, Any] | None = None,
        misconception: dict[str, Any] | None = None,
        student_struggling: bool = False,
        is_online: bool = True,
    ) -> dict[str, Any]:
        corrective = (
            generate_corrective_explanation(misconception, language=language)
            if misconception is not None
            else None
        )
        lesson_content = lesson.get("summary") if isinstance(lesson, dict) else None
        guided = self.tutor.guide(
            question=question,
            language=language,
            socratic_mode=True,
            student_struggling=student_struggling,
            lesson_id=lesson.get("id") if isinstance(lesson, dict) else None,
            lesson_content=lesson_content,
            subject=lesson.get("subject") if isinstance(lesson, dict) else None,
            is_online=is_online,
            downloaded_lessons=[lesson] if isinstance(lesson, dict) else None,
        )
        return {
            "guided_response": guided,
            "corrective_explanation": corrective,
        }

    def generate_targeted_practice(
        self,
        *,
        question_pool: list[dict[str, Any]],
        weak_topics: list[str] | None = None,
        topic: str | None = None,
        difficulty: str = "easy",
        limit: int = 3,
    ) -> list[dict[str, Any]]:
        selected = select_questions_for_learner(
            question_pool,
            topic=topic,
            difficulty=difficulty,
            weak_topics=weak_topics,
            limit=limit,
        )
        for q in selected:
            q.setdefault(
                "recommendation_reason",
                f"Selected for targeted practice on {q.get('topic', 'topic')} at {difficulty} difficulty.",
            )
        return selected

    def verify_and_measure_improvement(
        self,
        *,
        topic: str,
        pre_score: int,
        pre_total: int,
        post_score: int,
        post_total: int,
        misconception: dict[str, Any] | None = None,
        follow_up_answer: str | None = None,
        follow_up_correct: bool | None = None,
        progress_records: list[dict[str, Any]] | None = None,
        quiz_attempts: list[dict[str, Any]] | None = None,
        available_lessons: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        corrected_list: list[str] = []
        misconception_check = None
        if misconception is not None:
            misconception_check = verify_misconception_corrected(
                misconception,
                follow_up_answer=follow_up_answer,
                is_correct=follow_up_correct,
            )
            if misconception_check["status"] == "corrected":
                corrected_list.append(str(misconception.get("topic") or topic))

        improvement = measure_learning_improvement(
            topic=topic,
            pre_score=pre_score,
            pre_total=pre_total,
            post_score=post_score,
            post_total=post_total,
            corrected_misconceptions=corrected_list,
        )
        next_path = generate_learning_path(
            progress_records=progress_records,
            quiz_attempts=quiz_attempts,
            available_lessons=available_lessons,
        )
        return {
            "misconception_verification": misconception_check,
            "learning_improvement": improvement,
            "next_learning_path": next_path,
        }
