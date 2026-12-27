"""Unified Learner Intelligence facade composing Rounds 5–7 AI engines."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from ai.assessment_intelligence.confidence_calibration import analyze_confidence_calibration
from ai.cognitive_engine.concept_graph import ConceptGraph, build_class8_curriculum_graph
from ai.exam_intelligence.engine import ExamReadinessEngine
from ai.project_learning.engine import ProjectMentorEngine
from ai.retention_engine.engine import RetentionIntelligenceEngine


class UnifiedLearnerIntelligence:
    """Single consistent interface combining retention, readiness, confidence, and project evidence."""

    def __init__(self, graph: ConceptGraph | None = None) -> None:
        self.graph = graph or build_class8_curriculum_graph()
        self.retention_engine = RetentionIntelligenceEngine(graph=self.graph)
        self.exam_engine = ExamReadinessEngine(graph=self.graph)
        self.project_engine = ProjectMentorEngine(graph=self.graph)

    def build_student_snapshot(
        self,
        *,
        quiz_attempts: list[dict[str, Any]] | None = None,
        revision_history: list[dict[str, Any]] | None = None,
        progress_records: list[dict[str, Any]] | None = None,
        mock_exam_history: list[dict[str, Any]] | None = None,
        confidence_records: list[dict[str, Any]] | None = None,
        project_portfolio: list[dict[str, Any]] | None = None,
        unavailable_resources: list[str] | None = None,
        preferred_language: str = "en",
        reference_time: datetime | str | None = None,
        offline_mode: bool = True,
    ) -> dict[str, Any]:
        """Build a unified, non-contradictory student snapshot offline-first."""
        retention = self.retention_engine.run(
            quiz_attempts=quiz_attempts,
            revision_history=revision_history,
            progress_records=progress_records,
            preferred_language=preferred_language,
            reference_time=reference_time,
            offline_mode=offline_mode,
            include_active_recall=False,
        )
        exam = self.exam_engine.evaluate(
            quiz_attempts=quiz_attempts,
            revision_history=revision_history,
            progress_records=progress_records,
            mock_exam_history=mock_exam_history,
            confidence_records=confidence_records,
            preferred_language=preferred_language,
            reference_time=reference_time,
            offline_mode=offline_mode,
            include_mock_exam=False,
            precomputed_retention_result=retention,
        )
        confidence = (
            exam["confidence_calibration"]
            if exam.get("confidence_calibration") is not None
            else analyze_confidence_calibration(confidence_records)
        )

        studied_concepts = [
            cp["topic"]
            for cp in retention["longitudinal_profile"].get("concept_profiles", [])
            if cp.get("attempt_count", 0) >= 1
        ]
        project_recs = self.project_engine.discover_and_recommend(
            studied_concepts=studied_concepts,
            unavailable_resources=unavailable_resources,
        )

        insufficient_topics = [
            cp["topic"]
            for cp in retention["longitudinal_profile"].get("concept_profiles", [])
            if cp.get("state") == "insufficient_evidence"
        ]

        return {
            "offline_mode": offline_mode,
            "gemini_called": False,
            "source": "unified_learner_intelligence",
            "observed_performance": {
                "total_quiz_attempts": len(quiz_attempts or []),
                "total_mock_exams": len(mock_exam_history or []),
                "completed_lessons": retention["longitudinal_profile"]["base_learner_profile"]["completed_lessons"],
            },
            "estimated_knowledge": {
                "longitudinal_states": retention["longitudinal_profile"]["state_summary"],
                "syllabus_coverage_percent": exam["coverage_report"]["coverage_percent"],
                "readiness_status": exam["readiness_report"]["readiness_status"],
                "readiness_index": exam["readiness_report"]["readiness_index"],
            },
            "predicted_risk": {
                "high_forgetting_risk_topics": retention["retention_predictions"]["summary"]["high_risk_topics"],
                "overconfident_blind_spots": confidence.get("overconfident_blind_spots", []),
                "top_learning_priorities": retention["learning_priorities"]["recommended_actions"],
            },
            "model_confidence": {
                "readiness_confidence": exam["readiness_report"]["confidence"],
                "insufficient_evidence_topics": insufficient_topics,
            },
            "project_learning_evidence": {
                "recommended_projects": project_recs["recommendations"],
                "completed_portfolio_count": len(project_portfolio or []),
                "portfolio_entries": list(project_portfolio or []),
            },
        }
