"""QA Mutation & Resilience Fuzzing Suite (Python stdlib only).

Copies sample_data/ into isolated temp directories, injects controlled defects,
and verifies our validators/auditors reliably catch every bug without unhandled
tracebacks or modifying real repository files.
"""

import copy
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT_DIR / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import audit_a11y_and_performance as a11y_audit  # noqa: E402
import validate_lessons  # noqa: E402
import validate_quizzes  # noqa: E402

LESSONS_PATH = ROOT_DIR / "sample_data" / "lessons.json"
QUIZZES_PATH = ROOT_DIR / "sample_data" / "quizzes.json"
METRICS_JSON_PATH = ROOT_DIR / "docs" / "resilience-check-metrics.json"
REPORT_MD_PATH = ROOT_DIR / "docs" / "resilience-check-report.md"


def load_baselines():
    return (
        json.loads(LESSONS_PATH.read_text(encoding="utf-8")),
        json.loads(QUIZZES_PATH.read_text(encoding="utf-8")),
    )


def mutate_duplicate_lesson_id(doc):
    mut = copy.deepcopy(doc)
    mut["lessons"][1]["lessonId"] = mut["lessons"][0]["lessonId"]
    return mut


def mutate_duplicate_question_id(doc):
    mut = copy.deepcopy(doc)
    mut["questions"][1]["questionId"] = mut["questions"][0]["questionId"]
    return mut


def mutate_missing_required_field(doc):
    mut = copy.deepcopy(doc)
    del mut["lessons"][0]["summary"]
    return mut


def mutate_bad_option_and_answer(doc):
    mut = copy.deepcopy(doc)
    mut["questions"][0]["options"][0] = "   "
    mut["questions"][0]["correctAnswer"] = "NON_MATCHING_ANSWER"
    return mut


def mutate_strip_telugu_unicode(doc):
    mut = copy.deepcopy(doc)
    for l in mut["lessons"]:
        if l["languageCode"] == "te":
            l["topic"] = "Photosynthesis transliterated"
            l["title"] = "Mokkalalo Aahara Tayaari"
            l["shortDescription"] = "Simple description"
            l["contentNotice"] = "Sample notice"
            l["summary"] = "Summary without Telugu script"
            l["learningObjectives"] = ["Learn photosynthesis"]
            l["contentSections"] = [
                {"sectionId": "sec-1", "heading": "Heading", "body": "Body text", "keyPoints": ["Point 1"]}
            ]
            l["keyConcepts"] = [{"term": "Chlorophyll", "definition": "Green pigment"}]
            l["practiceQuestions"] = [
                {
                    "questionId": "q-1",
                    "type": "mcq",
                    "question": "Question text?",
                    "options": ["A", "B", "C", "D"],
                    "correctAnswerIndex": 0,
                    "correctAnswer": "A",
                    "explanation": "English explanation",
                }
            ]
            break
    return mut


def mutate_external_url_in_lessons(doc):
    mut = copy.deepcopy(doc)
    mut["lessons"][0]["shortDescription"] += " https://cdn.example.com/image.png"
    return mut


def run_resilience_checks():
    """Execute controlled mutation tests in temp directories and return structured results."""
    base_lessons, base_quizzes = load_baselines()
    results = []

    def record(fault_id, fault_name, validator_name, expected, actual, passed):
        results.append(
            {
                "faultId": fault_id,
                "fault": fault_name,
                "validator": validator_name,
                "expected": expected,
                "actual": actual,
                "status": "PASS" if passed else "FAIL",
            }
        )

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)

        # 0. Clean baseline sanity check (zero false positives)
        ok_l, _ = validate_lessons.validate_lessons_file(LESSONS_PATH)
        ok_q, _ = validate_quizzes.validate_quizzes_file(QUIZZES_PATH, LESSONS_PATH)
        record(
            "MUT-00",
            "Clean baseline data (no fault)",
            "validate_lessons + validate_quizzes",
            "Both return True (PASS)",
            f"lessons={ok_l}, quizzes={ok_q}",
            ok_l and ok_q,
        )

        # 1. Duplicate lesson_id
        f1 = tmp_dir / "dup_lessons.json"
        f1.write_text(json.dumps(mutate_duplicate_lesson_id(base_lessons), ensure_ascii=False), encoding="utf-8")
        ok1, msgs1 = validate_lessons.validate_lessons_file(f1)
        record(
            "MUT-01",
            "Duplicate lessonId injection",
            "validate_lessons.py",
            "Rejected (False)",
            msgs1[0] if msgs1 else "No message",
            not ok1,
        )

        # 2. Duplicate question_id
        f2 = tmp_dir / "dup_quizzes.json"
        f2.write_text(json.dumps(mutate_duplicate_question_id(base_quizzes), ensure_ascii=False), encoding="utf-8")
        ok2, msgs2 = validate_quizzes.validate_quizzes_file(f2, LESSONS_PATH)
        record(
            "MUT-02",
            "Duplicate questionId injection",
            "validate_quizzes.py",
            "Rejected (False)",
            msgs2[0] if msgs2 else "No message",
            not ok2,
        )

        # 3. Missing required field
        f3 = tmp_dir / "missing_field.json"
        f3.write_text(json.dumps(mutate_missing_required_field(base_lessons), ensure_ascii=False), encoding="utf-8")
        ok3, msgs3 = validate_lessons.validate_lessons_file(f3)
        record(
            "MUT-03",
            "Missing required 'summary' field",
            "validate_lessons.py",
            "Rejected (False)",
            msgs3[0] if msgs3 else "No message",
            not ok3,
        )

        # 4. Empty option & mismatched correctAnswer
        f4 = tmp_dir / "bad_answer.json"
        f4.write_text(json.dumps(mutate_bad_option_and_answer(base_quizzes), ensure_ascii=False), encoding="utf-8")
        ok4, msgs4 = validate_quizzes.validate_quizzes_file(f4, LESSONS_PATH)
        record(
            "MUT-04",
            "Empty option & mismatched correctAnswer",
            "validate_quizzes.py",
            "Rejected (False)",
            msgs4[0] if msgs4 else "No message",
            not ok4,
        )

        # 5. Transliterated English replacing Telugu Unicode
        f5 = tmp_dir / "no_telugu.json"
        f5.write_text(json.dumps(mutate_strip_telugu_unicode(base_lessons), ensure_ascii=False), encoding="utf-8")
        ok5, msgs5 = validate_lessons.validate_lessons_file(f5)
        record(
            "MUT-05",
            "Transliterated English replacing Telugu Unicode",
            "validate_lessons.py",
            "Rejected (False)",
            msgs5[0] if msgs5 else "No message",
            not ok5,
        )

        # 6. External https:// CDN URL injection (JSON + HTML)
        f6 = tmp_dir / "ext_url.json"
        f6.write_text(json.dumps(mutate_external_url_in_lessons(base_lessons), ensure_ascii=False), encoding="utf-8")
        ok6_json, _ = validate_lessons.validate_lessons_file(f6)
        bad_html = (
            "<!doctype html><html lang='en'><head><meta name='viewport' content='width=device-width'>"
            "<title>T</title><style>body{font-family:sans-serif;}</style></head>"
            "<body><main><h1>T</h1><script src='https://cdn.example.com/x.js'></script></main></body></html>"
        )
        res6_html = a11y_audit.audit_html_content(bad_html, "mut.html", sibling_dir=tmp_dir)
        record(
            "MUT-06",
            "External https:// CDN URL injection (JSON & HTML)",
            "validate_lessons + audit_a11y_and_performance",
            "Both rejected",
            f"json_ok={ok6_json}, html_status={res6_html['status']}",
            (not ok6_json) and (res6_html["status"] == "FAIL"),
        )

        # 7. Truncated / malformed JSON syntax
        f7 = tmp_dir / "truncated.json"
        f7.write_text('{"lessons": [{"lessonId": "SCI-G8-EN-001"', encoding="utf-8")
        ok7_l, msgs7_l = validate_lessons.validate_lessons_file(f7)
        ok7_q, _ = validate_quizzes.validate_quizzes_file(f7, LESSONS_PATH)
        record(
            "MUT-07",
            "Truncated / malformed JSON syntax",
            "validate_lessons + validate_quizzes",
            "Clean rejection, no traceback",
            msgs7_l[0] if msgs7_l else "No message",
            (not ok7_l) and (not ok7_q),
        )

    passed_count = sum(1 for r in results if r["status"] == "PASS")
    overall_pass = passed_count == len(results)
    metrics = {
        "generatedAtUtc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "overallStatus": "PASS" if overall_pass else "FAIL",
        "totalChecks": len(results),
        "passedChecks": passed_count,
        "failedChecks": len(results) - passed_count,
        "results": results,
    }
    METRICS_JSON_PATH.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")

    rows = "\n".join(
        f"| `{r['faultId']}` | {r['fault']} | `{r['validator']}` | {r['expected']} | **{r['status']}** |"
        for r in results
    )
    md = f"""# VidyaSetu – QA Mutation & Resilience Report

- **Generated (UTC):** `{metrics['generatedAtUtc']}`
- **Overall Result:** `{metrics['overallStatus']}` (`{passed_count}/{len(results)}` mutation checks passed)
- **Safety:** All faults injected inside isolated `tempfile` directories; real `sample_data/` files never modified.

| Fault ID | Fault Injected | Validator Tested | Expected Result | Status |
| :--- | :--- | :--- | :--- | :--- |
{rows}
"""
    REPORT_MD_PATH.write_text(md, encoding="utf-8")
    return metrics


def main():
    m = run_resilience_checks()
    print(
        f"[{m['overallStatus']}] Resilience mutation suite: "
        f"{m['passedChecks']}/{m['totalChecks']} fault-detection checks passed."
    )
    print(f"JSON: {METRICS_JSON_PATH.relative_to(ROOT_DIR)} | MD: {REPORT_MD_PATH.relative_to(ROOT_DIR)}")
    sys.exit(0 if m["overallStatus"] == "PASS" else 1)


if __name__ == "__main__":
    main()
