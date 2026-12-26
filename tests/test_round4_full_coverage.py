"""Comprehensive Round 4 regression & dataset integration tests."""

from __future__ import annotations

import json
import unittest
from pathlib import Path
from types import SimpleNamespace

from ai.assistant import VidyaSetuAssistant
from ai.config import AIConfig
from ai.misconceptions import detect_misconceptions, generate_corrective_explanation
from ai.quiz_generator import get_offline_quiz
from ai.terminology_manager import load_educational_terms
from ai.tutor import GuidedLearningEngine, InteractiveTeachingEngine, TeachingSession

LESSONS_PATH = Path(__file__).resolve().parent.parent / "data" / "class8_sample_lessons.json"


class _FakeModels:
    def __init__(self, text: str) -> None:
        self.text = text

    def generate_content(self, *, model: str, contents: str, config: dict):
        return SimpleNamespace(text=self.text)


class _FakeClient:
    def __init__(self, text: str) -> None:
        self.models = _FakeModels(text)


class TestRound4FullCoverage(unittest.TestCase):
    """Verify Class 8 sample lessons, expanded misconceptions, offline quizzes, and 6-stage tutoring."""

    def test_offline_retrieval_across_class8_sample_lessons_te_and_en(self) -> None:
        raw = json.loads(LESSONS_PATH.read_text(encoding="utf-8"))
        lessons = raw["lessons"]
        self.assertEqual(len(lessons), 5)

        assistant = VidyaSetuAssistant(config=AIConfig(api_key=None), client=None)

        te_res = assistant.ask(
            question="కణం అంటే ఏమిటి?",
            language="te",
            subject="Science",
            lesson_id="BIO001",
            is_online=False,
            downloaded_lessons=lessons,
        ).to_dict()
        self.assertTrue(te_res["success"])
        self.assertEqual(te_res["source"], "local_content")
        self.assertIn("కణం", te_res["response"])
        self.assertIsNotNone(te_res["latency_ms"])

        en_res = assistant.ask(
            question="What is the law of reflection?",
            language="en",
            subject="Science",
            lesson_id="PHY002",
            is_online=False,
            downloaded_lessons=lessons,
        ).to_dict()
        self.assertTrue(en_res["success"])
        self.assertEqual(en_res["source"], "local_content")
        self.assertIn("reflection", en_res["response"].lower())

    def test_expanded_offline_quiz_bank_topics(self) -> None:
        for topic in ("sound", "reflection", "linear equation", "percentage"):
            with self.subTest(topic=topic):
                quiz = get_offline_quiz(topic, assessment_mode=True)
                self.assertGreaterEqual(len(quiz), 1)
                self.assertIn("question_id", quiz[0])
                self.assertEqual(len(quiz[0]["options"]), 4)
                self.assertNotIn("correct_answer", quiz[0])

    def test_expanded_misconceptions_detected_and_corrected(self) -> None:
        cases = [
            ("sound travels in vacuum", "Sound"),
            ("angle of reflection is greater", "Reflection of Light"),
            ("2x + 6 = 14 gives 2x = 20", "Linear Equations"),
            ("area is 2(l+b)", "Area and Perimeter"),
        ]
        for text, expected_topic in cases:
            with self.subTest(topic=expected_topic):
                found = detect_misconceptions(student_text=text)
                self.assertGreaterEqual(len(found), 1)
                self.assertEqual(found[0]["topic"], expected_topic)
                corr = generate_corrective_explanation(found[0], language="en")
                self.assertIn("Corrective Explanation", corr["explanation_text"])

    def test_full_six_stage_interactive_teaching_session(self) -> None:
        assistant = VidyaSetuAssistant(
            config=AIConfig(api_key="valid-key"),
            client=_FakeClient("Step: Convert unlike fractions to equivalent fractions."),
        )
        engine = InteractiveTeachingEngine(GuidedLearningEngine(assistant))
        session = TeachingSession(topic="Fractions", language="en", subject="Mathematics")

        stages_seen = []
        for idx in range(6):
            res = engine.step(session, student_input=f"Student response {idx}")
            self.assertTrue(res["success"])
            stages_seen.append(res["teaching_stage"])

        self.assertEqual(
            stages_seen,
            ["intro", "simple_explanation", "step_by_step", "example", "checkpoint", "verification"],
        )
        self.assertEqual(len(session.understanding_checkpoints), 2)

    def test_expanded_terminology_dictionary_loaded(self) -> None:
        terms = load_educational_terms()
        self.assertGreaterEqual(len(terms), 25)


if __name__ == "__main__":
    unittest.main()
