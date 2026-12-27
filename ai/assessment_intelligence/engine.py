"""Unified Assessment Intelligence Engine integrating parsing, evaluation, and confidence."""

from __future__ import annotations

from typing import Any

from ai.assessment_intelligence.confidence_calibration import analyze_confidence_calibration
from ai.assessment_intelligence.question_paper_parser import parse_question_paper
from ai.assessment_intelligence.subjective_answer_evaluator import evaluate_subjective_answer


class AssessmentIntelligenceEngine:
    """Offline-first engine for question paper analysis, answer evaluation, and confidence calibration."""

    def analyze_paper_and_responses(
        self,
        *,
        question_paper_text: str | None = None,
        subjective_submissions: list[dict[str, Any]] | None = None,
        confidence_records: list[dict[str, Any]] | None = None,
        offline_mode: bool = True,
    ) -> dict[str, Any]:
        """Parse a question paper, evaluate descriptive/OCR answers, and calibrate confidence."""
        parsed_paper = (
            parse_question_paper(question_paper_text)
            if question_paper_text is not None
            else None
        )

        evaluated_answers: list[dict[str, Any]] = []
        total_awarded = 0.0
        total_possible = 0.0
        for sub in subjective_submissions or []:
            res = evaluate_subjective_answer(
                question=str(sub.get("question") or ""),
                student_answer=sub.get("student_answer"),
                reference_answer=str(sub.get("reference_answer") or ""),
                key_concepts=sub.get("key_concepts"),
                max_marks=float(sub.get("max_marks") or 2.0),
                input_mode=str(sub.get("input_mode") or "text"),
            )
            evaluated_answers.append(res)
            if res.get("marks_awarded") is not None:
                total_awarded += float(res["marks_awarded"])
                total_possible += float(res["max_marks"])

        calibration = analyze_confidence_calibration(confidence_records)

        return {
            "offline_mode": offline_mode,
            "gemini_called": False,
            "source": "local_assessment_intelligence_engine",
            "parsed_paper": parsed_paper,
            "subjective_evaluation": {
                "answers": evaluated_answers,
                "total_marks_awarded": round(total_awarded, 1),
                "total_possible_marks": round(total_possible, 1),
            },
            "confidence_calibration": calibration,
        }

    @staticmethod
    def subjective_evaluations_to_attempts(
        evaluated_answers: list[dict[str, Any]],
        *,
        topic_by_question: dict[str, str] | None = None,
        timestamp: str | None = None,
    ) -> list[dict[str, Any]]:
        """Convert evaluated subjective responses into quiz_attempts records for readiness."""
        topic_map = topic_by_question or {}
        attempts: list[dict[str, Any]] = []
        for ans in evaluated_answers:
            if ans.get("status") != "evaluated" or ans.get("marks_awarded") is None:
                continue
            q = str(ans.get("question") or "")
            topic = str(ans.get("topic") or topic_map.get(q) or "General")
            attempts.append({
                "topic": topic,
                "score": float(ans["marks_awarded"]),
                "total": float(ans["max_marks"]),
                "timestamp": timestamp,
            })
        return attempts
