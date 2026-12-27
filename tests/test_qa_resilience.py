"""Automated unit tests verifying QA mutation resilience and zero false positives."""

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT_DIR / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import run_qa_resilience_checks as res_qa  # noqa: E402
import validate_lessons  # noqa: E402
import validate_quizzes  # noqa: E402


def file_sha256(path: Path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class TestQaResilience(unittest.TestCase):
    """Ensure mutation helpers stay isolated and validators catch real injected bugs."""

    def test_mutations_do_not_modify_real_sample_data_files(self):
        before_l = file_sha256(res_qa.LESSONS_PATH)
        before_q = file_sha256(res_qa.QUIZZES_PATH)
        metrics = res_qa.run_resilience_checks()
        self.assertEqual(metrics["overallStatus"], "PASS")
        self.assertEqual(file_sha256(res_qa.LESSONS_PATH), before_l)
        self.assertEqual(file_sha256(res_qa.QUIZZES_PATH), before_q)

    def test_duplicate_id_and_bad_answer_faults_detected(self):
        base_l, base_q = res_qa.load_baselines()
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            fl = t / "dup_l.json"
            fl.write_text(json.dumps(res_qa.mutate_duplicate_lesson_id(base_l), ensure_ascii=False), encoding="utf-8")
            self.assertFalse(validate_lessons.validate_lessons_file(fl)[0])

            fq = t / "bad_q.json"
            fq.write_text(json.dumps(res_qa.mutate_bad_option_and_answer(base_q), ensure_ascii=False), encoding="utf-8")
            self.assertFalse(validate_quizzes.validate_quizzes_file(fq, res_qa.LESSONS_PATH)[0])

    def test_missing_telugu_external_url_and_malformed_json_detected(self):
        base_l, _ = res_qa.load_baselines()
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            ft = t / "no_te.json"
            ft.write_text(json.dumps(res_qa.mutate_strip_telugu_unicode(base_l), ensure_ascii=False), encoding="utf-8")
            self.assertFalse(validate_lessons.validate_lessons_file(ft)[0])

            fu = t / "ext_url.json"
            fu.write_text(json.dumps(res_qa.mutate_external_url_in_lessons(base_l), ensure_ascii=False), encoding="utf-8")
            self.assertFalse(validate_lessons.validate_lessons_file(fu)[0])

            fm = t / "bad.json"
            fm.write_text("{truncated", encoding="utf-8")
            self.assertFalse(validate_lessons.validate_lessons_file(fm)[0])

    def test_clean_baseline_passes_with_zero_false_positives(self):
        self.assertTrue(validate_lessons.validate_lessons_file(res_qa.LESSONS_PATH)[0])
        self.assertTrue(validate_quizzes.validate_quizzes_file(res_qa.QUIZZES_PATH, res_qa.LESSONS_PATH)[0])


if __name__ == "__main__":
    unittest.main()
