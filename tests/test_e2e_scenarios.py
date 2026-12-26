"""End-to-end QA scenarios for Round 3 (mocked Gemini, offline, cache, adaptive, edge cases)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from ai.adaptive_engine import analyze_student_performance
from ai.assistant import MAX_QUESTION_LENGTH, VidyaSetuAssistant
from ai.cache_manager import AIResponseCache
from ai.config import AIConfig
from ai.quiz_generator import grade_quiz_attempt, parse_practice_questions


class _FakeModels:
    def __init__(self, responses: list[str | Exception]) -> None:
        self._responses = list(responses)
        self.call_count = 0

    def generate_content(self, *, model: str, contents: str, config: dict):
        self.call_count += 1
        item = self._responses.pop(0) if self._responses else "Default response"
        if isinstance(item, Exception):
            raise item
        return SimpleNamespace(text=item)


class _FakeClient:
    def __init__(self, responses: list[str | Exception]) -> None:
        self.models = _FakeModels(responses)


class TestRound3EndToEndScenarios(unittest.TestCase):
    """Covers all 11 E2E scenarios and critical edge cases."""

    def test_online_then_offline_cache_then_reconnect_flow(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            cache = AIResponseCache(Path(tmpdir) / "e2e_cache.json")
            client = _FakeClient(
                [
                    "Evaporation happens at any temperature below boiling point.",
                    "Condensation turns water vapor back into liquid.",
                ]
            )
            assistant = VidyaSetuAssistant(config=AIConfig(api_key="valid-key"), client=client, cache=cache)

            # Scenario 1: Online question -> Gemini response
            r1 = assistant.ask(
                question="What is evaporation?",
                language="en",
                subject="Science",
                lesson_id="SCI08",
                is_online=True,
            ).to_dict()
            self.assertTrue(r1["success"])
            self.assertEqual(r1["source"], "gemini")

            # Scenario 2: Same question offline -> cached response (zero Gemini calls)
            r2 = assistant.ask(
                question="What is evaporation?",
                language="en",
                subject="Science",
                lesson_id="SCI08",
                is_online=False,
            ).to_dict()
            self.assertTrue(r2["success"])
            self.assertEqual(r2["source"], "local_cache")
            self.assertFalse(r2["is_generative"])
            self.assertEqual(client.models.call_count, 1)

            # Scenario 10: Reconnect and ask a new question -> Gemini works again
            r3 = assistant.ask(
                question="What is condensation?",
                language="en",
                subject="Science",
                lesson_id="SCI08",
                is_online=True,
            ).to_dict()
            self.assertTrue(r3["success"])
            self.assertEqual(r3["source"], "gemini")
            self.assertEqual(client.models.call_count, 2)
            self.assertGreaterEqual(cache.get_stats()["hits"], 1)

    def test_downloaded_lesson_telugu_english_and_mixed_languages(self) -> None:
        assistant = VidyaSetuAssistant(config=AIConfig(api_key=None), client=_FakeClient([]))
        lessons = [
            {
                "id": "BIO001",
                "title": "Cell Structure",
                "title_te": "కణ నిర్మాణం",
                "summary": "Cells are the building blocks of organisms.",
                "content": {
                    "sections": [
                        {
                            "heading_en": "Chloroplast",
                            "heading_te": "హరితరేణువు",
                            "body_en": "Chloroplasts help plants make food.",
                            "body_te": "హరితరేణువులు మొక్కలు ఆహారం తయారు చేయడంలో సహాయపడతాయి.",
                        }
                    ]
                },
            }
        ]

        # Scenario 3 & 4: Downloaded lesson + Telugu
        te = assistant.ask(
            question="హరితరేణువులు ఏమి చేస్తాయి?",
            language="te",
            is_online=False,
            downloaded_lessons=lessons,
        ).to_dict()
        self.assertTrue(te["success"])
        self.assertEqual(te["source"], "local_content")
        self.assertEqual(te["language"], "te")

        # Scenario 5: English
        en = assistant.ask(
            question="What do chloroplasts do?",
            language="en",
            is_online=False,
            downloaded_lessons=lessons,
        ).to_dict()
        self.assertTrue(en["success"])
        self.assertEqual(en["language"], "en")

        # Scenario 6: Mixed-language input with auto resolution -> bilingual
        mixed = assistant.ask(
            question="కణం అంటే what is cell structure?",
            language="auto",
            is_online=False,
            downloaded_lessons=lessons,
        ).to_dict()
        self.assertTrue(mixed["success"])
        self.assertEqual(mixed["language"], "bilingual")

    def test_quiz_generation_submission_feedback_and_adaptive_recommendation(self) -> None:
        mcq_json = json.dumps(
            [
                {
                    "question": "Which force opposes motion?",
                    "options": ["Gravity", "Friction", "Magnetic", "Electrostatic"],
                    "correct_answer": "Friction",
                    "explanation": "Friction acts opposite to the direction of motion.",
                    "difficulty": "easy",
                    "topic": "Friction",
                }
            ]
        )
        client = _FakeClient([mcq_json])
        assistant = VidyaSetuAssistant(config=AIConfig(api_key="valid-key"), client=client)

        # Scenario 7: Generate 4-option quiz in assessment_mode (answers hidden)
        quiz_res = assistant.ask(
            question="Friction",
            language="en",
            response_type="practice_questions",
            assessment_mode=True,
            is_online=True,
        ).to_dict()
        self.assertTrue(quiz_res["success"])
        self.assertEqual(len(quiz_res["structured_data"][0]["options"]), 4)
        self.assertNotIn("correct_answer", quiz_res["structured_data"][0])

        # Scenario 8: Student submits answer and receives feedback
        full_questions = parse_practice_questions(mcq_json, assessment_mode=False)
        graded = grade_quiz_attempt(full_questions, {0: "Gravity"})
        self.assertEqual(graded["score"], 0)
        self.assertFalse(graded["results"][0]["is_correct"])
        self.assertIn("opposite", graded["results"][0]["explanation"])

        # Scenario 9: Revision recommendation based on actual quiz activity
        analysis = analyze_student_performance(
            progress_records=[{"lesson_id": "PHY01", "status": "in_progress"}],
            quiz_attempts=[
                {"lesson_id": "PHY01", "score": 1, "total_questions": 5, "incorrect_topics": ["Friction"]},
                {"lesson_id": "PHY01", "score": 2, "total_questions": 5, "incorrect_topics": ["Friction"]},
            ],
        )
        self.assertIn("Friction", analysis["repeatedly_incorrect_topics"])
        self.assertTrue(any("Friction" in s for s in analysis["suggestions"]))

    def test_malformed_json_uses_offline_fallback_and_length_guard(self) -> None:
        # Scenario 11: Malformed Gemini JSON falls back to local predefined explanation
        client = _FakeClient(["{malformed json"])
        assistant = VidyaSetuAssistant(config=AIConfig(api_key="valid-key"), client=client)
        res = assistant.ask(
            question="Explain friction",
            language="en",
            response_type="explanation",
            is_online=True,
        ).to_dict()
        self.assertTrue(res["success"])
        self.assertEqual(res["source"], "predefined")
        self.assertFalse(res["is_generative"])

        # Edge case: Excessively long input rejected safely
        too_long = "a" * (MAX_QUESTION_LENGTH + 50)
        err = assistant.ask(question=too_long, language="en").to_dict()
        self.assertFalse(err["success"])
        self.assertEqual(err["error"]["code"], "INVALID_INPUT")

    def test_cache_invalidation_when_lesson_content_changes(self) -> None:
        cache = AIResponseCache()
        cache.set(
            "Explain cell",
            "en",
            "explanation",
            "Old explanation",
            "gemini-2.5-flash",
            lesson_id="BIO001",
            context_fingerprint="old_fp",
        )
        removed = cache.invalidate_on_lesson_change("BIO001", "new_fp")
        self.assertEqual(removed, 1)
        self.assertEqual(cache.get_stats()["entries"], 0)

    def test_followup_conversation_context_structured_recs_and_quiz_regen(self) -> None:
        valid_quiz = json.dumps(
            [
                {
                    "question": "Which organelle makes food in plant cells?",
                    "options": ["Mitochondria", "Chloroplast", "Ribosome", "Nucleus"],
                    "correct_answer": "Chloroplast",
                    "explanation": "Chloroplasts contain chlorophyll for photosynthesis.",
                    "difficulty": "easy",
                    "topic": "Cell Organelles",
                }
            ]
        )
        # First quiz response is invalid (3 options), second (regeneration) succeeds
        client = _FakeClient(
            [
                "A cell is the basic unit of life.",
                json.dumps([{"question": "Bad?", "options": ["A", "B", "C"], "correct_answer": "A", "explanation": "x", "difficulty": "easy", "topic": "Cell"}]),
                valid_quiz,
            ]
        )
        assistant = VidyaSetuAssistant(config=AIConfig(api_key="valid-key"), client=client)

        followup = assistant.ask(
            question="Give an example for this.",
            language="en",
            response_type="real_life_example",
            lesson_id="BIO001",
            lesson_content="Plant cells have cell walls and chloroplasts.",
            conversation_history=[{"role": "user", "content": "What is a plant cell?"}],
            is_online=True,
        ).to_dict()
        self.assertTrue(followup["success"])
        self.assertEqual(followup["context_mode"], "lesson_based")

        regen_quiz = assistant.ask(
            question="Plant cells",
            language="en",
            response_type="practice_questions",
            assessment_mode=True,
            is_online=True,
        ).to_dict()
        self.assertTrue(regen_quiz["success"])
        self.assertEqual(len(regen_quiz["structured_data"][0]["options"]), 4)

        analysis = analyze_student_performance(
            progress_records=[{"lesson_id": "BIO001", "status": "in_progress"}],
            quiz_attempts=[
                {"lesson_id": "BIO001", "score": 1, "total_questions": 5, "incorrect_topics": ["Chloroplast"]},
                {"lesson_id": "BIO001", "score": 2, "total_questions": 5, "incorrect_topics": ["Chloroplast"]},
            ],
        )
        rec = analysis["recommendations"][0]
        for field in ("topic", "recommendation", "reason", "suggested_difficulty", "related_lesson"):
            self.assertIn(field, rec)


if __name__ == "__main__":
    unittest.main()
