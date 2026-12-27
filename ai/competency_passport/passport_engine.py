"""Unified AI Competency Intelligence & Student Skill Passport Engine."""

from __future__ import annotations

from typing import Any

from ai.competency_passport.evidence_aggregator import aggregate_validated_evidence
from ai.competency_passport.mastery_analyzer import analyze_competency_mastery


class CompetencyPassportEngine:
    """Aggregates multimodal learning evidence into an explainable Student Skill Passport."""

    def generate_passport(
        self,
        *,
        student_id: str = "student",
        quiz_attempts: list[dict[str, Any]] | None = None,
        subjective_evaluations: list[dict[str, Any]] | None = None,
        mock_exam_results: list[dict[str, Any]] | None = None,
        lab_results: list[dict[str, Any]] | None = None,
        what_if_results: list[dict[str, Any]] | None = None,
        project_milestones: list[dict[str, Any]] | None = None,
        project_evaluations: list[dict[str, Any]] | None = None,
        oral_viva_summaries: list[dict[str, Any]] | None = None,
        teach_back_results: list[dict[str, Any]] | None = None,
        offline_mode: bool = True,
    ) -> dict[str, Any]:
        """Build an evidence-backed Student Skill Passport offline-first."""
        aggregated = aggregate_validated_evidence(
            quiz_attempts=quiz_attempts,
            subjective_evaluations=subjective_evaluations,
            mock_exam_results=mock_exam_results,
            lab_results=lab_results,
            what_if_results=what_if_results,
            project_milestones=project_milestones,
            project_evaluations=project_evaluations,
            oral_viva_summaries=oral_viva_summaries,
            teach_back_results=teach_back_results,
        )
        mastery = analyze_competency_mastery(aggregated)

        verified_count = sum(
            1
            for p in mastery["competency_profiles"]
            if p["proficiency"] in ("proficient", "exemplary")
        )

        return {
            "student_id": student_id,
            "offline_mode": offline_mode,
            "gemini_called": False,
            "source": "local_competency_passport_engine",
            "evidence_summary": {
                "total_validated_records": aggregated["total_validated_records"],
                "rejected_unverified_records": aggregated["rejected_unverified_records"],
            },
            "verified_proficient_competencies": verified_count,
            "total_competencies": len(mastery["competency_profiles"]),
            **mastery,
        }
