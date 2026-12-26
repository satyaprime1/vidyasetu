"""Comprehensive Round 4 QA tests (guided tutor, profiling, paths, misconceptions, assessment, eval)."""

from __future__ import annotations

import unittest
from types import SimpleNamespace

from ai.analytics import analyze_learning_session
from ai.assessment import analyze_submission_feedback, evaluate_mastery, plan_assessment
from ai.assistant import VidyaSetuAssistant
from ai.config import AIConfig
from ai.evaluation import (
    check_repeated_consistency,
    evaluate_round4_response,
    measure_latency,
    run_round4_benchmarks,
)
from ai.language import adapt_explanation_style
from ai.misconceptions import detect_misconceptions, generate_corrective_explanation
from ai.personalisation import generate_learning_path
from ai.profiling import build_learner_profile, compute_performance_trend
from ai.tutor import GuidedLearningEngine


class _FakeModels:
    def __init__(self, text: str | None = None, exc: Exception | None = None) -> None:
        self.text = text
        self.exc = exc

    def generate_content(self, *, model: str, contents: str, config: dict):
        if self.exc is not None:
            raise self.exc
        return SimpleNamespace(text=self.text)


class _FakeClient:
    def __init__(self, text: str | None = None, exc: Exception | None = None) -> None:
        self.models = _FakeModels(text=text, exc=exc)


class TestRound4AdvancedAI(unittest.TestCase):
    """Verify all Round 4 capabilities and edge cases."""

    def test_guided_learning_socratic_adaptation_and_verification(self) -> None:
        assistant = VidyaSetuAssistant(
            config=AIConfig(api_key="valid"),
            client=_FakeClient(text="మొదటి దశ: పీడనం = బలం / వైశాల్యం. వైశాల్యం తగ్గితే పీడనం ఏమవుతుంది?"),
        )
        engine = GuidedLearningEngine(assistant=assistant)

        socratic = engine.guide(
            question="Explain pressure",
            language="en",
            socratic_mode=True,
            student_struggling=True,
            adaptation_strategy="telugu_switch",
            lesson_id="PHY001",
            lesson_content="Pressure equals force divided by area.",
            is_online=True,
        )
        self.assertTrue(socratic["success"])
        self.assertEqual(socratic["teaching_mode"], "socratic")
        self.assertEqual(socratic["language"], "te")
        self.assertTrue(socratic["adapted"])
        self.assertIsNotNone(socratic["verification_question"])

        # Offline fallback regression check
        offline = engine.guide(question="Explain friction", language="en", is_online=False)
        self.assertTrue(offline["success"])
        self.assertFalse(offline["is_generative"])

        # Gemini failure handling
        failing = GuidedLearningEngine(
            VidyaSetuAssistant(config=AIConfig(api_key="valid"), client=_FakeClient(exc=TimeoutError("timeout")))
        ).guide(question="Explain quantum gravity", language="en", is_online=True)
        self.assertFalse(failing["success"])
        self.assertEqual(failing["error"]["code"], "API_TIMEOUT")

    def test_learner_profiling_insufficient_data_and_learning_path(self) -> None:
        # Insufficient data guard
        sparse = build_learner_profile(
            progress_records=[],
            quiz_attempts=[{"lesson_id": "BIO001", "topic": "Cell", "score": 3, "total_questions": 5}],
        )
        self.assertEqual(sparse["topic_profiles"][0]["status"], "insufficient_data")
        self.assertEqual(compute_performance_trend([60.0])["trend"], "insufficient_data")

        # Full profile + prerequisite-aware learning path
        profile = build_learner_profile(
            progress_records=[
                {"lesson_id": "BIO001", "status": "completed"},
                {"lesson_id": "MATH01", "status": "in_progress"},
            ],
            quiz_attempts=[
                {"lesson_id": "BIO001", "topic": "Cell", "score": 4, "total_questions": 5},
                {"lesson_id": "BIO001", "topic": "Cell", "score": 5, "total_questions": 5},
                {"lesson_id": "MATH01", "topic": "Fractions", "score": 1, "total_questions": 5, "incorrect_topics": ["Fractions"]},
                {"lesson_id": "MATH01", "topic": "Fractions", "score": 2, "total_questions": 5, "incorrect_topics": ["Fractions"]},
            ],
        )
        statuses = {tp["topic"]: tp["status"] for tp in profile["topic_profiles"]}
        self.assertEqual(statuses["Cell"], "mastered")
        self.assertEqual(statuses["Fractions"], "needs_revision")

        path = generate_learning_path(
            progress_records=[
                {"lesson_id": "BIO001", "status": "completed"},
                {"lesson_id": "MATH01", "status": "in_progress"},
            ],
            quiz_attempts=[
                {"lesson_id": "MATH01", "topic": "Fractions", "score": 1, "total_questions": 5, "incorrect_topics": ["Fractions"]},
                {"lesson_id": "MATH01", "topic": "Fractions", "score": 2, "total_questions": 5, "incorrect_topics": ["Fractions"]},
            ],
            current_lesson="MATH01",
            available_lessons=[
                {"id": "BIO001", "title": "Cell"},
                {"id": "MATH01", "title": "Fractions"},
                {"id": "MATH02", "title": "Algebra"},
            ],
            lesson_dependencies={"MATH02": ["MATH01"]},
        )
        self.assertEqual(path["suggested_difficulty"], "easy")
        self.assertIn("MATH01", path["lessons_to_revisit"])
        # MATH02 requires MATH01, so it should not appear in ready next_topics yet
        self.assertFalse(any(n["lesson_id"] == "MATH02" for n in path["next_topics"]))

    def test_misconception_detection_and_corrective_explanation(self) -> None:
        detected = detect_misconceptions(
            incorrect_attempts=[
                {"topic": "Force and Pressure", "selected_answer": "80 Pa", "student_reasoning": "pressure = force * area"},
                {"topic": "Force and Pressure", "selected_answer": "80 Pa"},
            ]
        )
        self.assertEqual(len(detected), 1)
        self.assertEqual(detected[0]["confidence"], "confirmed_pattern")
        corr = generate_corrective_explanation(detected[0], language="te")
        self.assertIn("సవరణ వివరణ", corr["explanation_text"])
        self.assertTrue(corr["follow_up_question"])

    def test_assessment_planning_mastery_and_feedback(self) -> None:
        plan = plan_assessment(
            assessment_mode="progressive",
            lesson_id="MATH01",
            quiz_attempts=[
                {"lesson_id": "MATH01", "topic": "Fractions", "score": 1, "total_questions": 5, "incorrect_topics": ["Fractions"]},
                {"lesson_id": "MATH01", "topic": "Fractions", "score": 1, "total_questions": 5, "incorrect_topics": ["Fractions"]},
            ],
        )
        self.assertEqual(plan["difficulty"], "easy")
        self.assertEqual(evaluate_mastery("Fractions", [80.0])["mastery_level"], "insufficient_evidence")
        self.assertEqual(evaluate_mastery("Cell", [85.0, 90.0])["mastery_level"], "mastered")

        fb = analyze_submission_feedback(
            questions=[
                {
                    "topic": "Force and Pressure",
                    "correct_answer": "5 Pa",
                    "explanation": "P = F / A = 20 / 4 = 5 Pa.",
                }
            ],
            submitted_answers={0: "80 Pa"},
        )
        self.assertFalse(fb[0]["is_correct"])
        self.assertEqual(fb[0]["concept_needing_attention"], "Force and Pressure")

    def test_session_analytics_bilingual_adapter_and_evaluation(self) -> None:
        session = analyze_learning_session(
            {
                "concepts_studied": ["Cell Structure", "Friction"],
                "questions_asked": ["What is a cell?"],
                "quiz_results": [{"topic": "Cell Structure", "score": 5, "total_questions": 5}],
                "mistakes": [{"topic": "Friction"}],
            }
        )
        self.assertIn("Cell Structure", session["concepts_understood"])
        self.assertIn("Friction", session["areas_needing_practice"])

        assistant_te = VidyaSetuAssistant(
            config=AIConfig(api_key="valid"),
            client=_FakeClient(text="కణం (Cell) అన్ని జీవుల ప్రాథమిక ప్రమాణం."),
        )
        adapted = adapt_explanation_style(assistant_te, question="What is a cell?", style="simple_te", is_online=True)
        self.assertTrue(adapted["success"])
        self.assertEqual(adapted["explanation_style"], "simple_te")

        eval_res = evaluate_round4_response(
            question="What is a cell?",
            response_payload={
                "success": True,
                "source": "gemini",
                "language": "en",
                "response_type": "explanation",
                "response": "A cell is the basic unit of life in all organisms.",
                "error": None,
                "context_mode": "lesson_based",
            },
            reference_keywords=["cell", "basic unit"],
            expected_personalized=True,
        )
        self.assertTrue(eval_res["overall_round4_pass"])

        consistency = check_repeated_consistency(
            [
                {"success": True, "language": "en", "response": "A cell is the basic unit of life."},
                {"success": True, "language": "en", "response": "A cell is the basic structural unit of life."},
            ]
        )
        self.assertTrue(consistency["consistent"])

        bench, elapsed_ms = measure_latency(run_round4_benchmarks)
        self.assertEqual(bench["dataset_summary"]["failed"], 0)
        self.assertGreaterEqual(elapsed_ms, 0.0)


if __name__ == "__main__":
    unittest.main()
