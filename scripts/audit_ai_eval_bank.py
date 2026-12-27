"""Audit sample_data/ai_fallback_eval_bank.json for grounding, Unicode, safety, and offline invariants."""

import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
BANK_PATH = ROOT_DIR / "sample_data" / "ai_fallback_eval_bank.json"
LESSONS_PATH = ROOT_DIR / "sample_data" / "lessons.json"
METRICS_PATH = ROOT_DIR / "docs" / "ai-eval-metrics.json"

TELUGU_UNICODE_RE = re.compile(r"[\u0C00-\u0C7F]")
EXTERNAL_URL_RE = re.compile(r"https?://", re.IGNORECASE)
SECRET_RE = re.compile(r"(AIza[0-9A-Za-z_-]{20,}|gsk_[0-9A-Za-z]{20,}|sk-[0-9A-Za-z]{20,})")


def main():
    failures = []
    if not BANK_PATH.exists():
        print(f"[FAIL] Missing file: {BANK_PATH}")
        sys.exit(1)

    raw = BANK_PATH.read_text(encoding="utf-8")
    if EXTERNAL_URL_RE.search(raw):
        failures.append("External URL detected inside ai_fallback_eval_bank.json.")
    if SECRET_RE.search(raw):
        failures.append("Potential hardcoded API key/secret detected.")

    doc = json.loads(raw)
    lessons_doc = json.loads(LESSONS_PATH.read_text(encoding="utf-8"))
    valid_lesson_ids = {l["lessonId"] for l in lessons_doc["lessons"]}
    scenarios = doc.get("scenarios", [])

    if not doc.get("isIllustrativeQaData"):
        failures.append("isIllustrativeQaData must be true.")
    if len(scenarios) < 30:
        failures.append(f"Expected >= 30 scenarios, found {len(scenarios)}.")

    eval_ids = set()
    lang_counts = Counter()
    cat_counts = Counter()

    for s in scenarios:
        eid = s.get("eval_id", "")
        if not eid or eid in eval_ids:
            failures.append(f"Duplicate or empty eval_id: '{eid}'.")
        eval_ids.add(eid)

        lid = s.get("lesson_id", "")
        if lid not in valid_lesson_ids:
            failures.append(f"{eid}: unknown lesson_id '{lid}'.")

        lang = s.get("language", "")
        cat = s.get("category", "")
        lang_counts[lang] += 1
        cat_counts[cat] += 1

        if not s.get("pass_criteria", "").strip():
            failures.append(f"{eid}: empty pass_criteria.")

        fallback = s.get("offline_fallback_response", "")
        if s.get("response_mode") != "offline_fallback":
            failures.append(f"{eid}: response_mode must be 'offline_fallback'.")
        if cat == "offline_fallback" and "[offline_fallback]" not in fallback:
            failures.append(f"{eid}: fallback response missing explicit [offline_fallback] marker.")

        if lang == "te":
            if not TELUGU_UNICODE_RE.search(s.get("student_prompt", "")):
                failures.append(f"{eid}: Telugu prompt missing Telugu Unicode.")
            if not TELUGU_UNICODE_RE.search(fallback):
                failures.append(f"{eid}: Telugu fallback response missing Telugu Unicode.")

    if cat_counts["grounded_qa"] < 20 or cat_counts["offline_fallback"] < 5 or cat_counts["safety_edge"] < 5:
        failures.append(f"Unbalanced category coverage: {dict(cat_counts)}.")

    overall_pass = len(failures) == 0
    metrics = {
        "generatedAtUtc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "overallStatus": "PASS" if overall_pass else "FAIL",
        "totalScenarios": len(scenarios),
        "languageCounts": dict(lang_counts),
        "categoryCounts": dict(cat_counts),
        "externalUrlCount": len(EXTERNAL_URL_RE.findall(raw)),
        "secretsFound": len(SECRET_RE.findall(raw)),
        "failures": failures,
    }
    METRICS_PATH.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")

    tag = "PASS" if overall_pass else "FAIL"
    print(
        f"[{tag}] AI eval bank audit: {len(scenarios)} scenarios "
        f"(en={lang_counts['en']}, te={lang_counts['te']}, "
        f"grounded={cat_counts['grounded_qa']}, fallback={cat_counts['offline_fallback']}, edge={cat_counts['safety_edge']})."
    )
    print(f"Metrics saved to: {METRICS_PATH.relative_to(ROOT_DIR)}")
    if failures:
        for f in failures:
            print(f"[FAIL] {f}")
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
