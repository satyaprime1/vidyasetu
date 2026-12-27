"""Unified Rounds 5–9 VidyaSetu AI Learning Cycle Pipeline."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from ai.cognitive_engine.concept_graph import ConceptGraph, build_class8_curriculum_graph
from ai.competency_passport.learning_roadmap import generate_competency_roadmap
from ai.competency_passport.passport_comparator import format_passport_summary
from ai.competency_passport.passport_engine import CompetencyPassportEngine
from ai.exam_intelligence.engine import ExamReadinessEngine
from ai.multimodal_studio.studio import AdaptiveMultimodalStudio
from ai.project_learning.engine import ProjectMentorEngine
from ai.retention_engine.engine import RetentionIntelligenceEngine


class VidyaSetuAIPipeline:
    """Single offline-first orchestrator connecting Retention, Exam, Multimodal, Project & Passport."""

    def __init__(self, graph: ConceptGraph | None = None) -> None:
        self.graph = graph or build_class8_curriculum_graph()
        self.retention_engine = RetentionIntelligenceEngine(graph=self.graph)
        self.exam_engine = ExamReadinessEngine(graph=self.graph)
        self.project_engine = ProjectMentorEngine(graph=self.graph)
        self.multimodal_studio = AdaptiveMultimodalStudio(graph=self.graph)
        self.passport_engine = CompetencyPassportEngine()

    def run_complete_learning_cycle(
        self,
        *,
        student_id: str = "student",
        lesson_id: str = "PHY_ELEC",
        lesson_title: str = "Electricity",
        lesson_content: str = (
            "Electric current is the flow of electric charge through a closed circuit. "
            "Battery voltage pushes electric current through wires."
        ),
        focus_concept: str = "Electric Current",
        quiz_attempts: list[dict[str, Any]] | None = None,
        revision_history: list[dict[str, Any]] | None = None,
        progress_records: list[dict[str, Any]] | None = None,
        mock_exam_history: list[dict[str, Any]] | None = None,
        confidence_records: list[dict[str, Any]] | None = None,
        lab_results: list[dict[str, Any]] | None = None,
        what_if_results: list[dict[str, Any]] | None = None,
        project_milestones: list[dict[str, Any]] | None = None,
        teach_back_results: list[dict[str, Any]] | None = None,
        unavailable_resources: list[str] | None = None,
        preferred_language: str = "en",
        weekly_minutes: int | None = None,
        reference_time: datetime | str | None = None,
        offline_mode: bool = True,
    ) -> dict[str, Any]:
        """Execute a complete, non-redundant Rounds 5–9 learning intelligence cycle."""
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

        projects = self.project_engine.discover_and_recommend(
            studied_concepts=[focus_concept],
            lesson_id=lesson_id,
            unavailable_resources=unavailable_resources,
        )

        multimodal_pack = self.multimodal_studio.build_learning_package(
            lesson_id=lesson_id,
            title=lesson_title,
            content=lesson_content,
            root_concept=focus_concept,
            language=preferred_language,
            offline_mode=offline_mode,
        )

        passport = self.passport_engine.generate_passport(
            student_id=student_id,
            quiz_attempts=quiz_attempts,
            mock_exam_results=mock_exam_history,
            lab_results=lab_results,
            what_if_results=what_if_results,
            project_milestones=project_milestones,
            teach_back_results=teach_back_results,
            offline_mode=offline_mode,
        )

        roadmap = generate_competency_roadmap(
            passport,
            focus_topic=focus_concept,
            weekly_minutes=weekly_minutes,
            language=preferred_language,
        )

        return {
            "student_id": student_id,
            "offline_mode": offline_mode,
            "gemini_called": False,
            "source": "vidyasetu_complete_ai_pipeline",
            "retention_summary": retention["longitudinal_profile"]["state_summary"],
            "exam_readiness": exam["readiness_report"],
            "project_recommendations": projects["recommendations"],
            "multimodal_package": multimodal_pack,
            "skill_passport": passport,
            "passport_summary_text": format_passport_summary(passport, language=preferred_language),
            "competency_roadmap": roadmap,
        }
