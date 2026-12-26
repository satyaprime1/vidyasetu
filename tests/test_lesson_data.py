"""Unit tests for VidyaSetu sample lesson data."""

import json
import re
import unittest
from pathlib import Path

LESSONS_PATH = Path(__file__).resolve().parent.parent / "sample_data" / "lessons.json"
TELUGU_UNICODE_RE = re.compile(r"[\u0C00-\u0C7F]")

REQUIRED_LESSON_FIELDS = (
    "lessonId",
    "translationGroupId",
    "schemaVersion",
    "grade",
    "subject",
    "topic",
    "language",
    "languageCode",
    "title",
    "shortDescription",
    "difficulty",
    "estimatedMinutes",
    "isIllustrativeSample",
    "contentNotice",
    "offlineReady",
    "requiresInternet",
    "externalDependencies",
    "tags",
    "learningObjectives",
    "contentSections",
    "keyConcepts",
    "realLifeExamples",
    "summary",
    "practiceQuestions",
    "version",
    "last_verified_date",
    "offline_cache_priority",
    "estimated_size_bytes",
)

VALID_SUBJECTS = {"Science", "Mathematics", "Environmental Science"}


def schema_signature(value):
    """Return a recursive key-and-type signature for structural comparison."""
    if isinstance(value, dict):
        return {key: schema_signature(val) for key, val in sorted(value.items())}
    if isinstance(value, list):
        return [schema_signature(value[0])] if value else []
    return type(value).__name__


class TestLessonData(unittest.TestCase):
    """Verify structure, completeness, and localization of sample_data/lessons.json."""

    @classmethod
    def setUpClass(cls):
        cls.raw_text = LESSONS_PATH.read_text(encoding="utf-8")
        cls.data = json.loads(cls.raw_text)
        cls.lessons = cls.data["lessons"]

    def test_json_loads_successfully(self):
        self.assertIsInstance(self.data, dict)
        self.assertIn("lessons", self.data)
        self.assertTrue(self.data["isIllustrativeSample"])
        self.assertTrue(self.data["offlineReady"])
        self.assertEqual(self.data["externalDependencies"], [])

    def test_lessons_exist_for_english_and_telugu(self):
        self.assertGreaterEqual(len(self.lessons), 10)
        en_lessons = [lesson for lesson in self.lessons if lesson["languageCode"] == "en"]
        te_lessons = [lesson for lesson in self.lessons if lesson["languageCode"] == "te"]
        self.assertEqual(len(en_lessons), len(te_lessons))
        self.assertGreaterEqual(len(en_lessons), 5)

    def test_lesson_ids_are_unique(self):
        lesson_ids = [lesson["lessonId"] for lesson in self.lessons]
        self.assertEqual(len(lesson_ids), len(set(lesson_ids)))

    def test_required_fields_are_present(self):
        for lesson in self.lessons:
            for field in REQUIRED_LESSON_FIELDS:
                self.assertIn(field, lesson, f"Missing field '{field}' in {lesson.get('lessonId')}")
            self.assertEqual(lesson["grade"], 8)
            self.assertIn(lesson["subject"], VALID_SUBJECTS)
            self.assertGreater(lesson["estimatedMinutes"], 0)
            self.assertGreater(lesson["estimated_size_bytes"], 0)
            self.assertIn(lesson["offline_cache_priority"], {"high", "medium", "low"})
            self.assertTrue(lesson["version"].strip())
            self.assertTrue(lesson["last_verified_date"].strip())
            self.assertTrue(lesson["realLifeExamples"])
            self.assertTrue(lesson["isIllustrativeSample"])
            self.assertTrue(lesson["offlineReady"])
            self.assertFalse(lesson["requiresInternet"])

    def test_both_lessons_have_three_practice_questions(self):
        for lesson in self.lessons:
            questions = lesson["practiceQuestions"]
            self.assertEqual(len(questions), 3)
            for q in questions:
                self.assertEqual(len(q["options"]), 4)
                idx = q["correctAnswerIndex"]
                self.assertIn(idx, range(4))
                self.assertEqual(q["correctAnswer"], q["options"][idx])
                self.assertTrue(q["explanation"].strip())

    def test_expected_languages_and_telugu_unicode(self):
        for lesson in self.lessons:
            if lesson["languageCode"] == "en":
                self.assertEqual(lesson["language"], "English")
                self.assertIsNone(
                    TELUGU_UNICODE_RE.search(json.dumps(lesson, ensure_ascii=False)),
                    f"English lesson {lesson['lessonId']} should not contain Telugu Unicode characters.",
                )
            elif lesson["languageCode"] == "te":
                self.assertEqual(lesson["language"], "Telugu")
                self.assertIsNotNone(TELUGU_UNICODE_RE.search(lesson["topic"]))
                self.assertIsNotNone(TELUGU_UNICODE_RE.search(lesson["title"]))
                self.assertIsNotNone(TELUGU_UNICODE_RE.search(lesson["summary"]))
            else:
                self.fail(f"Unexpected languageCode: {lesson['languageCode']}")

    def test_lesson_structures_are_consistent(self):
        base_schema = schema_signature(self.lessons[0])
        groups = {}
        for lesson in self.lessons:
            self.assertEqual(schema_signature(lesson), base_schema)
            groups.setdefault(lesson["translationGroupId"], {})[lesson["languageCode"]] = lesson

        for group_id, pair in groups.items():
            self.assertEqual(set(pair.keys()), {"en", "te"}, f"Incomplete bilingual pair for {group_id}")
            en_lesson, te_lesson = pair["en"], pair["te"]
            self.assertEqual(len(en_lesson["learningObjectives"]), len(te_lesson["learningObjectives"]))
            self.assertEqual(len(en_lesson["contentSections"]), len(te_lesson["contentSections"]))
            self.assertEqual(len(en_lesson["keyConcepts"]), len(te_lesson["keyConcepts"]))
            self.assertEqual(len(en_lesson["realLifeExamples"]), len(te_lesson["realLifeExamples"]))
            self.assertEqual(
                [q["correctAnswerIndex"] for q in en_lesson["practiceQuestions"]],
                [q["correctAnswerIndex"] for q in te_lesson["practiceQuestions"]],
            )


if __name__ == "__main__":
    unittest.main()
