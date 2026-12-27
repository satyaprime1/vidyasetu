"""Unit tests for Round 5 AI upgrades."""

from __future__ import annotations

import unittest
from types import SimpleNamespace

from ai.assistant import VidyaSetuAssistant
from ai.config import AIConfig
from ai.misconceptions import analyze_error_patterns, verify_misconception_corrected
from ai.personalisation import generate_learning_path
from ai.profiling import build_learner_profile
from ai.response_validator import validate_mcq_list
from ai.tutor import GuidedLearningEngine, InteractiveTeachingEngine, TeachingSession


class _FakeModels:
    def __init__(self, text: str) -> None:
        self.text = text

    def generate_content(self, *, model: str, contents: str, config: dict):
        return SimpleNamespace(text=self.text)


class _FakeClient:
    def __init__(self, text: str) -> None:
        self.models = _FakeModels(text)


class TestRound5Upgrades(unittest.TestCase):
    """Verify automatic struggle detection, consistency, careless vs conceptual, and distinct options."""

    def test_interactive_engine_detects_struggle_phrase_in_telugu_and_verifies_understanding(self) -> None:
        assistant = VidyaSetuAssistant(
            config=AIConfig(api_key="valid-key"),
            client=_FakeClient("సరళమైన వివరణ: కణం జీవుల ప్రాథమిక ప్రమాణం."),
        )
        engine = InteractiveTeachingEngine(GuidedLearningEngine(assistant))
        session = TeachingSession(topic="Cell", language="te", stage_index=4)  # at checkpoint

        # Telugu struggle phrase holds at checkpoint and adapts
        r1 = engine.step(session, student_input="నాకు అర్థం కాలేదు")
        self.assertTrue(r1["adapted"])
        self.assertFalse(r1["understanding_verified"])
        self.assertEqual(r1["next_stage"], "checkpoint")

        # Meaningful student answer verifies understanding and advances to verification
        r2 = engine.step(session, student_input="కణం అనేది జీవుల ప్రాథమిక ప్రమాణం")
        self.assertTrue(r2["understanding_verified"])
        self.assertEqual(r2["next_stage"], "verification")

    def test_learner_profile_computes_learning_consistency(self) -> None:
        consistent = build_learner_profile(
            quiz_attempts=[
                {"lesson_id": "L1", "topic": "Cell", "score": 4, "total_questions": 5},
                {"lesson_id": "L1", "topic": "Cell", "score": 5, "total_questions": 5},
            ]
        )
        self.assertEqual(consistent["learning_consistency"], "consistent")

        variable = build_learner_profile(
            quiz_attempts=[
                {"lesson_id": "L1", "topic": "Cell", "score": 1, "total_questions": 5},
                {"lesson_id": "L1", "topic": "Cell", "score": 5, "total_questions": 5},
            ]
        )
        self.assertEqual(variable["learning_consistency"], "variable")

    def test_error_pattern_distinguishes_careless_mistake_from_confirmed_pattern(self) -> None:
        careless = analyze_error_patterns(
            [{"topic": "Friction", "selected_answer": "Weight"}],
            overall_accuracy=90.0,
        )
        self.assertEqual(careless["Friction"]["classification"], "possible_careless_mistake")

        confirmed = analyze_error_patterns(
            [
                {"topic": "Friction", "selected_answer": "Weight"},
                {"topic": "Friction", "selected_answer": "Mass"},
            ],
            overall_accuracy=90.0,
        )
        self.assertEqual(confirmed["Friction"]["classification"], "confirmed_pattern")

    def test_validate_mcq_list_rejects_duplicate_options(self) -> None:
        with self.assertRaises(ValueError):
            validate_mcq_list(
                [
                    {
                        "question": "What is the basic unit of life?",
                        "options": ["Cell", "cell", "Atom", "Organ"],
                        "correct_answer": "Cell",
                        "explanation": "Cell is the basic unit.",
                        "difficulty": "easy",
                        "topic": "Cell",
                    }
                ]
            )

    def test_tutor_next_activity_misconception_verification_and_harder_readiness(self) -> None:
        assistant = VidyaSetuAssistant(
            config=AIConfig(api_key="valid-key"),
            client=_FakeClient("Great! You explained it well."),
        )
        engine = InteractiveTeachingEngine(GuidedLearningEngine(assistant))
        session = TeachingSession(topic="Fractions", language="en", stage_index=5)  # verification stage
        step_res = engine.step(session, student_input="We convert to equivalent fractions first.")
        self.assertTrue(step_res["understanding_verified"])
        self.assertIn("practice quiz", step_res["recommended_next_activity"].lower())

        misc = {"topic": "Force and Pressure", "triggers": ("pressure = force * area",)}
        self.assertEqual(verify_misconception_corrected(misc, is_correct=True)["status"], "corrected")
        self.assertEqual(
            verify_misconception_corrected(misc, follow_up_answer="pressure = force * area")["status"],
            "persisting",
        )
        self.assertEqual(verify_misconception_corrected(misc, follow_up_answer="")["status"], "insufficient_evidence")

        ready_path = generate_learning_path(
            progress_records=[{"lesson_id": "BIO001", "status": "completed"}],
            quiz_attempts=[
                {"lesson_id": "BIO001", "topic": "Cell", "score": 5, "total_questions": 5},
                {"lesson_id": "BIO001", "topic": "Cell", "score": 4, "total_questions": 5},
            ],
        )
        self.assertTrue(ready_path["ready_for_harder_concept"])
        self.assertIn("mastery", ready_path["readiness_reason"].lower())


if __name__ == "__main__":
    unittest.main()
