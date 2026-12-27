"""Automated unit tests for AI fallback eval bank and Learning Insights rules."""

import json
import re
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
BANK_PATH = ROOT_DIR / "sample_data" / "ai_fallback_eval_bank.json"
LESSONS_PATH = ROOT_DIR / "sample_data" / "lessons.json"
TELUGU_UNICODE_RE = re.compile(r"[\u0C00-\u0C7F]")


def lesson_full_text(lesson):
    parts = [lesson["title"], lesson["topic"], lesson["shortDescription"], lesson["summary"]]
    for s in lesson["contentSections"]:
        parts.extend([s["heading"], s["body"], *s["keyPoints"]])
    for c in lesson["keyConcepts"]:
        parts.extend([c["term"], c["definition"]])
    parts.extend(lesson.get("realLifeExamples", []))
    return " ".join(parts).casefold()


def validate_and_fallback(prompt, lesson_id, eval_by_lesson):
    """Simulate safe prompt validation and offline fallback selection."""
    if not isinstance(prompt, str) or not prompt.strip():
        return {"ok": False, "mode": "validation_error", "message": "Prompt cannot be empty."}
    matches = eval_by_lesson.get(lesson_id, [])
    if not matches:
        return {"ok": False, "mode": "offline_fallback", "message": "No local excerpt found."}
    return {"ok": True, "mode": "offline_fallback", "message": matches[0]["offline_fallback_response"]}


def classify_insights(topic_scores):
    """Classify mastery, detect weak topics (< 70%), and order revision priority ascending."""
    classified = []
    for topic, pct in topic_scores.items():
        if pct >= 80.0:
            tier = "Mastered"
        elif pct >= 70.0:
            tier = "Developing"
        else:
            tier = "Needs Revision"
        classified.append({"topic": topic, "accuracy": pct, "tier": tier})
    classified.sort(key=lambda item: (item["accuracy"], item["topic"]))
    weak = [c["topic"] for c in classified if c["tier"] == "Needs Revision"]
    return classified, weak


class TestAiFallbackAndInsights(unittest.TestCase):
    """Verify AI eval bank grounding, offline fallbacks, safety, Unicode, and Insights rules."""

    @classmethod
    def setUpClass(cls):
        cls.bank = json.loads(BANK_PATH.read_text(encoding="utf-8"))
        cls.scenarios = cls.bank["scenarios"]
        lessons_doc = json.loads(LESSONS_PATH.read_text(encoding="utf-8"))
        cls.lessons_by_id = {l["lessonId"]: l for l in lessons_doc["lessons"]}
        cls.eval_by_lesson = {}
        for s in cls.scenarios:
            cls.eval_by_lesson.setdefault(s["lesson_id"], []).append(s)

    def test_every_scenario_references_existing_lesson_and_schema(self):
        self.assertGreaterEqual(len(self.scenarios), 30)
        for s in self.scenarios:
            self.assertIn(s["lesson_id"], self.lessons_by_id)
            self.assertIn(s["language"], {"en", "te"})
            self.assertEqual(s["response_mode"], "offline_fallback")
            self.assertTrue(s["pass_criteria"].strip())

    def test_grounding_keywords_match_referenced_lesson_text(self):
        for s in self.scenarios:
            full_text = lesson_full_text(self.lessons_by_id[s["lesson_id"]])
            for kw in s["grounding_keywords"]:
                self.assertIn(
                    kw.casefold(),
                    full_text,
                    f"{s['eval_id']}: keyword '{kw}' missing from {s['lesson_id']}",
                )

    def test_empty_and_malformed_prompts_return_safe_validation_errors(self):
        for bad_prompt in ("", "   ", None, 12345):
            res = validate_and_fallback(bad_prompt, "SCI-G8-EN-001", self.eval_by_lesson)
            self.assertFalse(res["ok"])
            self.assertEqual(res["mode"], "validation_error")

    def test_offline_fallback_matcher_returns_local_excerpt(self):
        res = validate_and_fallback("Summarize photosynthesis", "SCI-G8-EN-001", self.eval_by_lesson)
        self.assertTrue(res["ok"])
        self.assertEqual(res["mode"], "offline_fallback")
        self.assertTrue(len(res["message"]) > 10)

    def test_telugu_unicode_survives_lookup_and_serialization(self):
        te_items = [s for s in self.scenarios if s["language"] == "te"]
        self.assertGreaterEqual(len(te_items), 10)
        roundtripped = json.loads(json.dumps(te_items, ensure_ascii=False))
        for item in roundtripped:
            self.assertIsNotNone(TELUGU_UNICODE_RE.search(item["student_prompt"]))
            self.assertIsNotNone(TELUGU_UNICODE_RE.search(item["offline_fallback_response"]))

    def test_learning_insights_weak_topics_mastery_and_priority_order(self):
        mock_scores = {
            "Water Conservation": 92.0,
            "Linear Equations": 33.3,
            "Plant Nutrition (Advanced)": 66.7,
            "Human Nutrition": 75.0,
        }
        classified, weak = classify_insights(mock_scores)
        # Revision priority ordered lowest accuracy first
        self.assertEqual(classified[0]["topic"], "Linear Equations")
        self.assertEqual(classified[0]["tier"], "Needs Revision")
        self.assertEqual(classified[-1]["topic"], "Water Conservation")
        self.assertEqual(classified[-1]["tier"], "Mastered")
        self.assertEqual(weak, ["Linear Equations", "Plant Nutrition (Advanced)"])


if __name__ == "__main__":
    unittest.main()
