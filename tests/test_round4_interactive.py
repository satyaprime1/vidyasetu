"""Unit tests for InteractiveTeachingEngine, evidence_analyzer, and question_selector."""

from __future__ import annotations

import unittest
from types import SimpleNamespace

from ai.assessment import select_questions_for_learner
from ai.assistant import VidyaSetuAssistant
from ai.config import AIConfig
from ai.profiling import assess_evidence_confidence, build_learner_profile
from ai.tutor import GuidedLearningEngine, InteractiveTeachingEngine, TeachingSession


class _FakeModels:
    def __init__(self, text: str) -> None:
        self.text = text

    def generate_content(self, *, model: str, contents: str, config: dict):
        return SimpleNamespace(text=self.text)


class _FakeClient:
    def __init__(self, text: str) -> None:
        self.models = _FakeModels(text)


class TestRound4InteractiveModules(unittest.TestCase):
    """Verify TeachingSession stages, evidence confidence, and question selection."""

    def test_interactive_teaching_session_progression_and_struggle_hold(self) -> None:
        assistant = VidyaSetuAssistant(
            config=AIConfig(api_key="valid-key"),
            client=_FakeClient("A denominator shows total equal parts."),
        )
        engine = InteractiveTeachingEngine(GuidedLearningEngine(assistant))
        session = TeachingSession(topic="Fractions", language="en")

        r1 = engine.step(session, student_input="Why do we convert denominators?")
        self.assertTrue(r1["success"])
        self.assertEqual(r1["teaching_stage"], "intro")
        self.assertEqual(r1["next_stage"], "simple_explanation")

        # When struggling, stage holds at simple_explanation while adapting
        r2 = engine.step(session, student_input="Still confused", student_struggling=True)
        self.assertTrue(r2["adapted"])
        self.assertEqual(r2["next_stage"], "simple_explanation")

    def test_evidence_confidence_and_profile_confidence_field(self) -> None:
        self.assertEqual(assess_evidence_confidence(1, 0)["confidence"], "low")
        self.assertEqual(assess_evidence_confidence(2, 1)["confidence"], "moderate")
        self.assertEqual(assess_evidence_confidence(4, 0)["confidence"], "high")

        profile = build_learner_profile(
            quiz_attempts=[
                {"lesson_id": "MATH01", "topic": "Fractions", "score": 1, "total_questions": 5, "incorrect_topics": ["Fractions"]},
                {"lesson_id": "MATH01", "topic": "Fractions", "score": 2, "total_questions": 5, "incorrect_topics": ["Fractions"]},
            ]
        )
        self.assertEqual(profile["topic_profiles"][0]["confidence"], "moderate")

    def test_question_selector_prioritizes_weak_topics_and_difficulty(self) -> None:
        pool = [
            {"question_id": "q1", "topic": "Cell", "difficulty": "hard"},
            {"question_id": "q2", "topic": "Fractions", "difficulty": "easy"},
            {"question_id": "q3", "topic": "Fractions", "difficulty": "hard"},
        ]
        selected = select_questions_for_learner(
            pool,
            topic="Fractions",
            difficulty="easy",
            weak_topics=["Fractions"],
            limit=2,
        )
        self.assertEqual(len(selected), 2)
        self.assertEqual(selected[0]["question_id"], "q2")


if __name__ == "__main__":
    unittest.main()
