"""Unified Exam Readiness & Smart Preparation Engine composing Rounds 5 & 6."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from ai.assessment_intelligence.confidence_calibration import analyze_confidence_calibration
from ai.cognitive_engine.concept_graph import ConceptGraph, build_class8_curriculum_graph
from ai.exam_intelligence.coverage_engine import analyze_syllabus_coverage
from ai.exam_intelligence.exam_performance_analyzer import analyze_mock_exam_performance
from ai.exam_intelligence.mock_exam_generator import generate_mock_exam
from ai.exam_intelligence.preparation_planner import generate_preparation_plan
from ai.exam_intelligence.readiness_evaluator import evaluate_exam_readiness
from ai.exam_intelligence.readiness_explainer import explain_readiness_gaps
from ai.exam_intelligence.syllabus_analyzer import analyze_syllabus
from ai.retention_engine.engine import RetentionIntelligenceEngine
from ai.retention_engine.longitudinal_analyzer import analyze_longitudinal_history
from ai.retention_engine.retention_predictor import predict_retention_for_profile


class ExamReadinessEngine:
    """Offline-first orchestrator for syllabus coverage, readiness, mock exams, and study plans."""

    def __init__(self, graph: ConceptGraph | None = None) -> None:
        self.graph = graph or build_class8_curriculum_graph()
        self.retention_engine = RetentionIntelligenceEngine(graph=self.graph)

    def evaluate(
        self,
        *,
        syllabus: list[dict[str, Any]] | None = None,
        subject: str = "Science",
        quiz_attempts: list[dict[str, Any]] | None = None,
        revision_history: list[dict[str, Any]] | None = None,
        progress_records: list[dict[str, Any]] | None = None,
        mock_exam_history: list[dict[str, Any]] | None = None,
        confidence_records: list[dict[str, Any]] | None = None,
        exam_date: str | datetime | None = None,
        daily_study_minutes: int | None = None,
        preferred_language: str = "en",
        reference_time: datetime | str | None = None,
        offline_mode: bool = True,
        include_mock_exam: bool = True,
        mock_exam_questions: int = 6,
        precomputed_retention_result: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Run the full exam readiness and preparation pipeline offline-first."""
        syllabus_data = analyze_syllabus(syllabus, subject=subject, graph=self.graph)

        retention_result = (
            precomputed_retention_result
            if precomputed_retention_result is not None
            else self.retention_engine.run(
                quiz_attempts=quiz_attempts,
                revision_history=revision_history,
                progress_records=progress_records,
                preferred_language=preferred_language,
                reference_time=reference_time,
                offline_mode=offline_mode,
                include_active_recall=False,
            )
        )

        coverage_report = analyze_syllabus_coverage(
            syllabus_data,
            longitudinal_profile=retention_result["longitudinal_profile"],
            retention_predictions=retention_result["retention_predictions"],
            progress_records=progress_records,
        )

        readiness_report = evaluate_exam_readiness(
            coverage_report,
            longitudinal_profile=retention_result["longitudinal_profile"],
            retention_predictions=retention_result["retention_predictions"],
            mock_exam_history=mock_exam_history,
        )

        confidence_calibration = (
            analyze_confidence_calibration(confidence_records)
            if confidence_records is not None
            else None
        )
        blind_spots = (
            confidence_calibration.get("overconfident_blind_spots", [])
            if confidence_calibration
            else []
        )

        preparation_plan = generate_preparation_plan(
            coverage_report=coverage_report,
            readiness_report=readiness_report,
            prerequisite_plans=retention_result["prerequisite_plans"],
            revision_schedule=retention_result["revision_schedule"],
            overconfident_blind_spots=blind_spots,
            exam_date=exam_date,
            daily_study_minutes=daily_study_minutes,
            reference_time=reference_time,
        )

        explanations = explain_readiness_gaps(
            coverage_report,
            prerequisite_plans=retention_result["prerequisite_plans"],
            revision_strategies=retention_result["revision_strategies"],
        )

        mock_exam = None
        if include_mock_exam:
            weak_topics = coverage_report.get("revision_topics") or coverage_report.get("unstudied_topics")
            mock_exam = generate_mock_exam(
                syllabus_data,
                mode="personalized" if weak_topics else "general",
                weak_topics=weak_topics,
                total_questions=mock_exam_questions,
                assessment_mode=True,
            )

        return {
            "offline_mode": offline_mode,
            "gemini_called": False,
            "source": "local_exam_readiness_engine",
            "syllabus": syllabus_data,
            "coverage_report": coverage_report,
            "readiness_report": readiness_report,
            "preparation_plan": preparation_plan,
            "readiness_explanations": explanations,
            "confidence_calibration": confidence_calibration,
            "mock_exam": mock_exam,
            "retention_summary": {
                "state_summary": retention_result["longitudinal_profile"]["state_summary"],
                "due_revisions": retention_result["revision_schedule"]["due_now_count"],
            },
        }

    def analyze_and_update_after_mock(
        self,
        *,
        questions_with_answers: list[dict[str, Any]],
        submitted_answers: dict[str, str],
        syllabus: list[dict[str, Any]] | None = None,
        subject: str = "Science",
        prior_quiz_attempts: list[dict[str, Any]] | None = None,
        revision_history: list[dict[str, Any]] | None = None,
        progress_records: list[dict[str, Any]] | None = None,
        confidence_records: list[dict[str, Any]] | None = None,
        reference_time: datetime | str | None = None,
        time_spent_minutes: float | None = None,
    ) -> dict[str, Any]:
        """Analyze completed mock exam and recompute updated readiness and study plan."""
        syllabus_data = analyze_syllabus(syllabus, subject=subject, graph=self.graph)
        pre_longitudinal = analyze_longitudinal_history(
            quiz_attempts=prior_quiz_attempts,
            revision_history=revision_history,
            progress_records=progress_records,
            reference_time=reference_time,
        )
        pre_predictions = predict_retention_for_profile(pre_longitudinal)
        performance = analyze_mock_exam_performance(
            questions_with_answers,
            submitted_answers,
            syllabus_data=syllabus_data,
            retention_predictions=pre_predictions,
            time_spent_minutes=time_spent_minutes,
        )

        # Convert topic-wise mock performance into timestamped attempts for updated readiness
        ts = (
            reference_time.isoformat()
            if isinstance(reference_time, datetime)
            else str(reference_time or pre_longitudinal["reference_time"])
        )
        updated_attempts = list(prior_quiz_attempts or [])
        for topic, stats in performance["topic_performance"].items():
            updated_attempts.append({
                "topic": topic,
                "score": stats["correct"],
                "total": stats["total"],
                "timestamp": ts,
            })

        updated_eval = self.evaluate(
            syllabus=syllabus,
            subject=subject,
            quiz_attempts=updated_attempts,
            revision_history=revision_history,
            progress_records=progress_records,
            mock_exam_history=[{"percentage": performance["percentage"]}],
            confidence_records=confidence_records,
            reference_time=reference_time,
            include_mock_exam=False,
        )

        return {
            "mock_performance": performance,
            "updated_readiness": updated_eval["readiness_report"],
            "updated_preparation_plan": updated_eval["preparation_plan"],
            "updated_coverage": updated_eval["coverage_report"],
        }
