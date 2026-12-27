"""Round 5 flagship AI Learning Intelligence Engine, grounding, and 11-step demo tests."""

from __future__ import annotations

import json
import unittest
from pathlib import Path
from types import SimpleNamespace

from ai import (
    LearningIntelligenceEngine,
    VidyaSetuAssistant,
    classify_mastery_stage,
    generate_diagnostic_assessment,
    ground_answer_in_lesson,
    measure_learning_improvement,
)
from ai.config import AIConfig
from ai.tutor import GuidedLearningEngine

LESSONS_PATH = Path(__file__).resolve().parent.parent / "data" / "class8_sample_lessons.json"


class _DemoModels:
    def __init__(self, text: str) -> None:
        self.text = text

    def generate_content(self, *, model: str, contents: str, config: dict):
        return SimpleNamespace(text=self.text)


class _DemoClient:
    def __init__(self, text: str) -> None:
        self.models = _DemoModels(text)


class TestRound5LearningIntelligenceEngine(unittest.TestCase):
    """Verify 11-step judge demo, diagnostic dedup, pre/post measurement, and grounding."""

    def test_11_step_judge_demo_with_synthetic_student(self) -> None:
        lessons = json.loads(LESSONS_PATH.read_text(encoding="utf-8"))["lessons"]
        phy_lesson = next(l for l in lessons if l["id"] == "PHY001")

        assistant = VidyaSetuAssistant(
            config=AIConfig(api_key="demo-key"),
            client=_DemoClient("పీడనం = బలం / వైశాల్యం (P = F / A). వైశాల్యం తగ్గితే పీడనం పెరుగుతుంది."),
        )
        engine = LearningIntelligenceEngine(tutor=GuidedLearningEngine(assistant))

        # 1-2. Diagnostic assessment
        diag = engine.run_diagnostic(phy_lesson, limit=1)
        self.assertEqual(diag["status"], "ready")
        self.assertNotIn("correct_answer", diag["questions"][0])

        # 3-4. Synthetic student answers incorrectly with misconception
        analysis = engine.analyse_and_identify(
            progress_records=[{"lesson_id": "PHY001", "status": "in_progress"}],
            quiz_attempts=[
                {"lesson_id": "PHY001", "topic": "Force and Pressure", "score": 0, "total_questions": 2, "incorrect_topics": ["Force and Pressure"]},
                {"lesson_id": "PHY001", "topic": "Force and Pressure", "score": 1, "total_questions": 2, "incorrect_topics": ["Force and Pressure"]},
            ],
            incorrect_attempts=[
                {"topic": "Force and Pressure", "selected_answer": "150 Pa", "student_reasoning": "pressure = force * area"},
                {"topic": "Force and Pressure", "selected_answer": "150 Pa"},
            ],
        )
        self.assertEqual(len(analysis["identified_misconceptions"]), 1)
        misc = analysis["identified_misconceptions"][0]

        # 5-6. Explain in Telugu + follow-up verification question
        teach = engine.teach_concept(
            question="పీడనం ఎలా కనుగొనాలి?",
            language="te",
            lesson=phy_lesson,
            misconception=misc,
            is_online=True,
        )
        self.assertTrue(teach["guided_response"]["success"])
        self.assertIn("సవరణ వివరణ", teach["corrective_explanation"]["explanation_text"])
        self.assertIsNotNone(teach["guided_response"]["verification_question"])

        # 7. Targeted practice
        practice = engine.generate_targeted_practice(
            question_pool=phy_lesson["quiz"],
            weak_topics=["Force and Pressure"],
            difficulty="medium",
            limit=1,
        )
        self.assertEqual(len(practice), 1)
        self.assertIn("recommendation_reason", practice[0])

        # 8-11. Reassess, compare pre/post improvement, and recommend next path
        outcome = engine.verify_and_measure_improvement(
            topic="Force and Pressure",
            pre_score=0,
            pre_total=2,
            post_score=2,
            post_total=2,
            misconception=misc,
            follow_up_correct=True,
            progress_records=[{"lesson_id": "PHY001", "status": "completed"}],
            quiz_attempts=[
                {"lesson_id": "PHY001", "topic": "Force and Pressure", "score": 2, "total_questions": 2},
                {"lesson_id": "PHY001", "topic": "Force and Pressure", "score": 2, "total_questions": 2},
            ],
            available_lessons=lessons,
        )
        self.assertEqual(outcome["misconception_verification"]["status"], "corrected")
        self.assertEqual(outcome["learning_improvement"]["observed_delta_percent"], 100.0)
        self.assertTrue(outcome["next_learning_path"]["ready_for_harder_concept"])

    def test_diagnostic_avoids_repeated_questions_and_mastery_stages(self) -> None:
        lessons = json.loads(LESSONS_PATH.read_text(encoding="utf-8"))["lessons"]
        bio = next(l for l in lessons if l["id"] == "BIO001")
        diag = generate_diagnostic_assessment(bio, previous_question_ids=["bio-q1"], limit=1)
        self.assertEqual(diag["questions"][0]["question_id"], "bio-q2")

        self.assertEqual(classify_mastery_stage(None, 0), "Not Started")
        self.assertEqual(classify_mastery_stage(50.0, 1), "Emerging")
        self.assertEqual(classify_mastery_stage(70.0, 2), "Developing")
        self.assertEqual(classify_mastery_stage(90.0, 2), "Mastered")
        self.assertEqual(classify_mastery_stage(40.0, 3), "Needs Reassessment")

    def test_grounding_citations_and_insufficient_content_notice(self) -> None:
        lessons = json.loads(LESSONS_PATH.read_text(encoding="utf-8"))["lessons"]
        bio = next(l for l in lessons if l["id"] == "BIO001")

        supported = ground_answer_in_lesson(
            question="What do chloroplasts do in plant cells?",
            response_text="Plant cells have chloroplasts for photosynthesis.",
            lesson=bio,
            language="en",
        )
        self.assertEqual(supported["grounding_status"], "lesson_supported")
        self.assertEqual(supported["source_references"][0]["lesson_id"], "BIO001")

        unsupported = ground_answer_in_lesson(
            question="What is the boiling point of liquid nitrogen?",
            response_text="Liquid nitrogen boils at -196 C.",
            lesson=bio,
            language="en",
        )
        self.assertEqual(unsupported["grounding_status"], "insufficient_content")
        self.assertEqual(unsupported["source_references"], [])
        self.assertIsNotNone(unsupported["uncertainty_notice"])


if __name__ == "__main__":
    unittest.main()
