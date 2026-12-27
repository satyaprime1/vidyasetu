"""Audit all sample_data/*.json assets for offline readiness and low-bandwidth compliance."""

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SAMPLE_DATA_DIR = ROOT_DIR / "sample_data"
METRICS_PATH = ROOT_DIR / "docs" / "offline-readiness-metrics.json"

CORE_BUNDLE_BUDGET_BYTES = 500 * 1024  # 500 KB budget for core lesson + quiz data
EXTERNAL_URL_RE = re.compile(r"https?://", re.IGNORECASE)
TELUGU_UNICODE_RE = re.compile(r"[\u0C00-\u0C7F]")


def check_telugu_entries(data, filename, failures):
    """Verify every Telugu lesson/question/event contains Telugu Unicode characters."""
    if "lessons" in data:
        for lesson in data["lessons"]:
            if lesson.get("languageCode") == "te":
                blob = f"{lesson.get('topic', '')} {lesson.get('title', '')} {lesson.get('summary', '')}"
                if not TELUGU_UNICODE_RE.search(blob):
                    failures.append(f"{filename}: Telugu lesson {lesson.get('lessonId')} missing Telugu Unicode.")
    if "questions" in data:
        for q in data["questions"]:
            if q.get("languageCode") == "te":
                blob = f"{q.get('question', '')} {q.get('explanation', '')}"
                if not TELUGU_UNICODE_RE.search(blob):
                    failures.append(f"{filename}: Telugu question {q.get('questionId')} missing Telugu Unicode.")


def main():
    json_files = sorted(SAMPLE_DATA_DIR.glob("*.json"))
    if not json_files:
        print("[FAIL] No JSON files found in sample_data/.")
        sys.exit(1)

    failures = []
    file_metrics = []
    core_bundle_bytes = 0
    total_bytes = 0

    for jf in json_files:
        size_bytes = jf.stat().st_size
        total_bytes += size_bytes
        if jf.name in {"lessons.json", "quizzes.json"}:
            core_bundle_bytes += size_bytes

        try:
            raw_text = jf.read_text(encoding="utf-8")
            data = json.loads(raw_text)
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            failures.append(f"{jf.name}: UTF-8/JSON parse error: {exc}")
            file_metrics.append(
                {"file": f"sample_data/{jf.name}", "sizeBytes": size_bytes, "status": "FAIL"}
            )
            continue

        urls = EXTERNAL_URL_RE.findall(raw_text)
        # pwa_audit_fixtures.json intentionally includes a negative-test CDN URL for SW defect detection
        is_negative_pwa_fixture = jf.name == "pwa_audit_fixtures.json"
        if urls and not is_negative_pwa_fixture:
            failures.append(f"{jf.name}: found {len(urls)} external URL(s) breaking offline guarantee.")

        check_telugu_entries(data, jf.name, failures)

        file_metrics.append(
            {
                "file": f"sample_data/{jf.name}",
                "sizeBytes": size_bytes,
                "sizeKB": round(size_bytes / 1024, 2),
                "externalUrlCount": len(urls),
                "status": "PASS" if (not urls or is_negative_pwa_fixture) else "FAIL",
            }
        )

    within_budget = core_bundle_bytes <= CORE_BUNDLE_BUDGET_BYTES
    if not within_budget:
        failures.append(
            f"Core bundle ({core_bundle_bytes} bytes) exceeds {CORE_BUNDLE_BUDGET_BYTES} byte budget."
        )

    overall_pass = len(failures) == 0
    metrics_doc = {
        "generatedAtUtc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "overallStatus": "PASS" if overall_pass else "FAIL",
        "coreBundleBytes": core_bundle_bytes,
        "coreBundleKB": round(core_bundle_bytes / 1024, 2),
        "coreBundleBudgetBytes": CORE_BUNDLE_BUDGET_BYTES,
        "withinBudget": within_budget,
        "totalSampleDataBytes": total_bytes,
        "totalSampleDataKB": round(total_bytes / 1024, 2),
        "files": file_metrics,
        "failures": failures,
    }
    METRICS_PATH.write_text(json.dumps(metrics_doc, indent=2) + "\n", encoding="utf-8")

    status_tag = "PASS" if overall_pass else "FAIL"
    print(f"[{status_tag}] Offline readiness audit: {len(file_metrics)} files, core={core_bundle_bytes:,} bytes ({core_bundle_bytes/1024:.2f} KB / 500 KB budget).")
    print("-" * 74)
    print(f"{'File':<38} {'Bytes':>10} {'KB':>10} {'URLs':>6} {'Status':>8}")
    print("-" * 74)
    for item in file_metrics:
        print(
            f"{item['file']:<38} {item['sizeBytes']:>10,} {item.get('sizeKB', 0):>10.2f} {item.get('externalUrlCount', -1):>6} {item['status']:>8}"
        )
    print("-" * 74)
    print(f"Total sample_data/ footprint: {total_bytes:,} bytes ({total_bytes/1024:.2f} KB)")
    print(f"Metrics saved to: {METRICS_PATH.relative_to(ROOT_DIR)}")
    if failures:
        for f in failures:
            print(f"[FAIL] {f}")
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
