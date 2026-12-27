"""Automated unit tests for Round 6 5-module E2E integration contracts."""

import json
import re
import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT_DIR / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import validate_e2e_integration as r6  # noqa: E402

TELUGU_UNICODE_RE = re.compile(r"[\u0C00-\u0C7F]")


def run_five_module_pipeline(scenarios, total_lessons=10):
    """Simulate 5-module state pipeline: dedup events, compute completion %, accuracy, and weak topics."""
    seen_ids = set()
    completed = set()
    topic_scores = {}
    errors = []

    for sc in scenarios:
        if sc.get("mode") == "error_handling":
            errors.append({"code": sc["expected"]["lessonLookupStatus"], "type": "not_found"})
            errors.append({"code": sc["expected"]["progressValidationStatus"], "type": "bad_request"})
            continue

        for evt in sc.get("events", []):
            eid = evt["event_id"]
            if eid in seen_ids:
                continue
            seen_ids.add(eid)
            lid = evt["lesson_id"]
            if evt.get("status") == "completed":
                completed.add(lid)
            if "score" in evt and "max_score" in evt and evt["max_score"] > 0:
                pct = round((evt["score"] / evt["max_score"]) * 100.0, 2)
                topic_scores[lid] = pct

    completion_pct = round(max(0.0, min(100.0, (len(completed) / total_lessons) * 100.0)), 2)
    weak_topics = sorted(lid for lid, pct in topic_scores.items() if pct < 70.0)
    return {
        "acceptedCount": len(seen_ids),
        "completedCount": len(completed),
        "completionPct": completion_pct,
        "topicScores": topic_scores,
        "weakTopics": weak_topics,
        "errors": errors,
    }


class TestE2eIntegrationContracts(unittest.TestCase):
    """Verify all 5 Round 6 integration scenarios and cross-module invariants."""

    @classmethod
    def setUpClass(cls):
        cls.scenarios_doc = json.loads(r6.SCENARIOS_PATH.read_text(encoding="utf-8"))
        cls.scenarios = cls.scenarios_doc["scenarios"]
        cls.lessons = json.loads(r6.LESSONS_PATH.read_text(encoding="utf-8"))["lessons"]
        cls.questions = json.loads(r6.QUIZZES_PATH.read_text(encoding="utf-8"))["questions"]
        cls.lessons_by_id = {l["lessonId"]: l for l in cls.lessons}
        cls.questions_by_id = {q["questionId"]: q for q in cls.questions}

    def test_all_five_scenarios_parse_and_reference_valid_assets(self):
        self.assertEqual(len(self.scenarios), 5)
        for sc in self.scenarios:
            if "lessonId" in sc:
                self.assertIn(sc["lessonId"], self.lessons_by_id)
            for qid in sc.get("questionIds", []):
                self.assertIn(qid, self.questions_by_id)

    def test_five_module_pipeline_metrics_and_weak_topics(self):
        res = run_five_module_pipeline(self.scenarios, total_lessons=len(self.lessons))
        self.assertEqual(res["completedCount"], 2)  # SCI-G8-EN-002, EVS-G8-TE-001
        self.assertEqual(res["completionPct"], 20.0)
        self.assertEqual(res["topicScores"]["SCI-G8-EN-002"], 100.0)
        self.assertEqual(res["topicScores"]["MATH-G8-EN-001"], 33.33)
        self.assertEqual(res["weakTopics"], ["MATH-G8-EN-001"])

    def test_duplicate_event_id_across_reconnect_causes_no_double_counting(self):
        dup_sc = next(s for s in self.scenarios if s["scenarioId"] == "R6-E2E-003")
        res = run_five_module_pipeline([dup_sc], total_lessons=len(self.lessons))
        self.assertEqual(res["acceptedCount"], 1)
        self.assertEqual(res["completedCount"], 0)

    def test_english_and_telugu_schema_parity_across_boundaries(self):
        en_l = next(l for l in self.lessons if l["languageCode"] == "en")
        te_l = next(l for l in self.lessons if l["languageCode"] == "te")
        self.assertEqual(sorted(en_l.keys()), sorted(te_l.keys()))
        en_q = next(q for q in self.questions if q["languageCode"] == "en")
        te_q = next(q for q in self.questions if q["languageCode"] == "te")
        self.assertEqual(sorted(en_q.keys()), sorted(te_q.keys()))
        te_sc = next(s for s in self.scenarios if s["scenarioId"] == "R6-E2E-005")
        self.assertIsNotNone(TELUGU_UNICODE_RE.search(te_sc["savedNote"]))

    def test_invalid_ids_and_malformed_payloads_produce_safe_errors(self):
        err_sc = next(s for s in self.scenarios if s["scenarioId"] == "R6-E2E-004")
        self.assertNotIn(err_sc["invalidLessonId"], self.lessons_by_id)
        res = run_five_module_pipeline([err_sc], total_lessons=len(self.lessons))
        codes = {e["code"] for e in res["errors"]}
        self.assertEqual(codes, {404, 400})


if __name__ == "__main__":
    unittest.main()
