"""Unified QA runner: discovers validators and unit tests, audits sample_data sizes, and writes docs/latest-qa-report.md."""

import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT_DIR / "scripts"
TESTS_DIR = ROOT_DIR / "tests"
SAMPLE_DATA_DIR = ROOT_DIR / "sample_data"
REPORT_PATH = ROOT_DIR / "docs" / "latest-qa-report.md"


def discover_checks():
    """Discover validator scripts in scripts/ (excluding runner & generators) and unittest suite in tests/."""
    checks = []
    excluded = {
        Path(__file__).name,
        "generate_qa_dashboard.py",
        "generate_content_preview.py",
        "generate_study_packet.py",
        "generate_progress_report.py",
        "generate_sync_visualizer.py",
        "generate_ai_qa_simulator.py",
        "generate_qa_portal.py",
        "generate_bilingual_glossary.py",
        "generate_r7_conflict_viewer.py",
        "generate_r8_integration_dashboard.py",
        "generate_r9_insights_dashboard.py",
        "generate_r10_judge_portal.py",
        "generate_r11_submission_sheet.py",
        "verify_r11_submission_ready.py",
        "verify_r10_release_freeze.py",
        "simulate_student_journey.py",
        "simulate_sync_engine_qa.py",
        "run_qa_resilience_checks.py",
        "run_api_smoke_tests.py",
        "track_qa_regression.py",
    }
    for script in sorted(SCRIPTS_DIR.glob("*.py")):
        if script.name in excluded:
            continue
        checks.append(
            (
                f"Validator: {script.name}",
                [sys.executable, str(script)],
            )
        )
    if TESTS_DIR.exists():
        checks.append(
            (
                "Unit Tests: tests/",
                [sys.executable, "-B", "-m", "unittest", "discover", "-s", str(TESTS_DIR), "-v"],
            )
        )
    return checks


def audit_sample_data():
    """Measure byte sizes and record counts of sample_data/*.json files."""
    audits = []
    for json_file in sorted(SAMPLE_DATA_DIR.glob("*.json")):
        size_bytes = json_file.stat().st_size
        detail = f"{size_bytes:,} bytes ({size_bytes / 1024:.2f} KB)"
        try:
            data = json.loads(json_file.read_text(encoding="utf-8"))
            if "lessons" in data:
                detail += f" | {len(data['lessons'])} lessons"
            elif "questions" in data:
                detail += f" | {len(data['questions'])} questions"
            elif data.get("isQaFixtureData"):
                detail += " | QA sync fixtures"
        except (OSError, json.JSONDecodeError) as exc:
            detail += f" | JSON error: {exc}"
        audits.append((json_file.name, size_bytes, detail))
    return audits


def run_check(name, command):
    """Execute a single QA check and capture output, exit code, and duration."""
    start = time.perf_counter()
    proc = subprocess.run(
        command,
        cwd=str(ROOT_DIR),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    elapsed = time.perf_counter() - start
    combined = "\n".join(part for part in (proc.stdout.strip(), proc.stderr.strip()) if part)
    first_line = combined.splitlines()[0] if combined else "(no output)"
    if name.startswith("Unit Tests:") and combined:
        for line in reversed(combined.splitlines()):
            if line.startswith("Ran "):
                first_line = line
                break
    return {
        "name": name,
        "returncode": proc.returncode,
        "elapsed": elapsed,
        "summary": first_line,
        "output": combined,
    }


def write_markdown_report(timestamp_utc, results, audits):
    """Persist the exact QA run results to docs/latest-qa-report.md."""
    failures = [r for r in results if r["returncode"] != 0]
    total_bytes = sum(item[1] for item in audits)

    lines = [
        "# VidyaSetu – Latest Automated QA Report",
        "",
        f"- **Generated (UTC):** `{timestamp_utc}`",
        f"- **Runner:** `scripts/run_qa_checks.py`",
        f"- **Overall Result:** `{'PASS' if not failures else 'FAIL'}` ({len(results) - len(failures)}/{len(results)} checks passed)",
        "",
        "## 1. Checks Executed",
        "",
        "| Check Name | Status | Exit Code | Duration (s) | Details |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for r in results:
        status = "PASS" if r["returncode"] == 0 else "FAIL"
        lines.append(
            f"| {r['name']} | {status} | {r['returncode']} | {r['elapsed']:.3f} | {r['summary']} |"
        )

    lines.extend(
        [
            "",
            "## 2. Low-Bandwidth Payload Audit (`sample_data/*.json`)",
            "",
            "| File | Size (Bytes) | Size (KB) | Notes |",
            "| :--- | :--- | :--- | :--- |",
        ]
    )
    for fname, size_bytes, detail in audits:
        notes = detail.split("|", 1)[1].strip() if "|" in detail else "JSON payload"
        lines.append(f"| `sample_data/{fname}` | {size_bytes:,} | {size_bytes / 1024:.2f} KB | {notes} |")
    lines.append(f"| **Total** | **{total_bytes:,}** | **{total_bytes / 1024:.2f} KB** | Offline-ready UTF-8 JSON |")

    lines.extend(["", "## 3. Raw Check Outputs", ""])
    for r in results:
        lines.append(f"### {r['name']}")
        lines.append("```text")
        lines.append(r["output"] or "(no output)")
        lines.append("```")
        lines.append("")

    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")


def main():
    timestamp_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    checks = discover_checks()
    audits = audit_sample_data()
    results = [run_check(name, cmd) for name, cmd in checks]
    failures = [r for r in results if r["returncode"] != 0]

    print("=" * 84)
    print(f"VIDYASETU AUTOMATED QA RUNBOOK ({timestamp_utc})")
    print("=" * 84)
    print(f"{'Check Name':<30} {'Status':<8} {'Duration':<10} {'Details'}")
    print("-" * 84)
    for r in results:
        status = "PASS" if r["returncode"] == 0 else "FAIL"
        print(f"{r['name']:<30} {status:<8} {r['elapsed']:<10.3f} {r['summary']}")
    print("-" * 84)
    print("Low-Bandwidth Sample Data Sizes:")
    for fname, _, detail in audits:
        print(f"  - sample_data/{fname}: {detail}")
    print("-" * 84)
    print(f"Total Checks: {len(results)} | Passed: {len(results) - len(failures)} | Failed: {len(failures)}")

    write_markdown_report(timestamp_utc, results, audits)
    print(f"Report written to: {REPORT_PATH.relative_to(ROOT_DIR)}")

    import generate_qa_dashboard

    precomputed = [
        {
            "name": r["name"],
            "status": "PASS" if r["returncode"] == 0 else "FAIL",
            "returncode": r["returncode"],
            "durationSeconds": round(r["elapsed"], 3),
            "details": r["summary"],
        }
        for r in results
    ]
    dash_summary = generate_qa_dashboard.generate_dashboard(precomputed_checks=precomputed)
    print(f"Dashboard written to: docs/qa-dashboard.html ({dash_summary['overallStatus']})")
    print(f"Summary JSON written to: docs/qa-summary.json")

    import generate_content_preview
    import generate_progress_report
    import generate_study_packet

    l_cnt, q_cnt = generate_content_preview.generate_preview()
    print(f"Previewer written to: docs/content-preview.html ({l_cnt} lessons, {q_cnt} quiz MCQs)")

    c_cnt, s_cnt = generate_study_packet.generate_study_packet()
    print(f"Study packet written to: docs/study-packet.html ({c_cnt} flashcards, {s_cnt} sheets)")

    p_cnt = generate_progress_report.generate_progress_report()
    print(f"Progress demo written to: docs/student-progress-demo.html ({p_cnt} scenarios)")

    import simulate_student_journey
    import simulate_sync_engine_qa
    import generate_ai_qa_simulator
    import generate_sync_visualizer

    ai_cnt = generate_ai_qa_simulator.generate_ai_simulator()
    print(f"AI QA simulator written to: docs/ai-fallback-qa-simulator.html ({ai_cnt} scenarios)")

    sim_results = simulate_student_journey.run_and_write_reports()
    print(f"E2E simulation written to: docs/e2e-simulation-report.md ({sim_results['overallStatus']})")

    sync_out = simulate_sync_engine_qa.run_simulation()
    print(f"Sync stress report written to: docs/sync-qa-report.md ({sync_out['overallStatus']})")
    sync_rows = generate_sync_visualizer.generate_visualizer()
    print(f"Sync visualizer written to: docs/sync-qa-visualizer.html ({sync_rows} trace rows)")

    import generate_bilingual_glossary
    import generate_qa_portal
    import generate_r11_submission_sheet
    import generate_r7_conflict_viewer
    import generate_r8_integration_dashboard
    import generate_r9_insights_dashboard
    import run_api_smoke_tests
    import run_qa_resilience_checks
    import track_qa_regression

    r7_steps = generate_r7_conflict_viewer.generate_viewer()
    print(f"R7 conflict timeline written to: docs/r7-conflict-timeline.html ({r7_steps} steps)")

    r8_rows = generate_r8_integration_dashboard.generate_dashboard()
    print(f"R8 integration dashboard written to: docs/r8-integration-dashboard.html ({r8_rows} endpoints)")

    r9_rows = generate_r9_insights_dashboard.generate_dashboard()
    print(f"R9 insights dashboard written to: docs/r9-insights-dashboard.html ({r9_rows} audit rows)")

    reg_ok, _, reg_created = track_qa_regression.run_regression_check()
    print(f"Regression diff written to: docs/qa-regression-diff.md ({'BASELINE CREATED' if reg_created else ('PASS' if reg_ok else 'REGRESSED')})")

    smoke_report = run_api_smoke_tests.run_smoke_tests(mode="dry-run")
    print(
        f"API smoke tests (dry-run) written to: docs/api-smoke-test-report.md "
        f"({smoke_report['passedChecks']}/{smoke_report['totalChecks']} {smoke_report['overallStatus']})"
    )

    glossary_cnt = generate_bilingual_glossary.generate_glossary()
    print(f"Bilingual glossary written to: docs/bilingual-glossary.html ({glossary_cnt} terms)")

    res_metrics = run_qa_resilience_checks.run_resilience_checks()
    print(f"Resilience report written to: docs/resilience-check-report.md ({res_metrics['overallStatus']})")

    r11_cnt = generate_r11_submission_sheet.generate_cheatsheet()
    print(f"R11 Q&A cheat-sheet written to: docs/r11-judge-qa-cheatsheet.html ({r11_cnt} cards)")

    portal_cnt = generate_qa_portal.generate_portal()
    print(f"QA Portal written to: docs/qa-portal.html ({portal_cnt} verified links)")

    r10_failed = False
    if "--skip-r10" not in sys.argv:
        import generate_r10_judge_portal
        import verify_r10_release_freeze
        import verify_r11_submission_ready

        r10_manifest = verify_r10_release_freeze.run_freeze_audit(write_outputs=True, run_runner=False)
        r10_cards = generate_r10_judge_portal.generate_judge_portal()
        print(
            f"R10 freeze: {r10_manifest['releaseStatus']} "
            f"(html={r10_manifest['htmlFilesAudited']}, urls={r10_manifest['htmlExternalUrlsTotal']}, "
            f"sha256={r10_manifest['releaseFingerprintSha256'][:12]})"
        )
        print(f"Judge Command Center written to: docs/r10-judge-command-center.html ({r10_cards} cards)")
        # Re-render QA portal so R10/R11 links are included once generated.
        portal_cnt = generate_qa_portal.generate_portal()
        r11_audit = verify_r11_submission_ready.run_submission_audit(write_outputs=True)
        print(
            f"R11 submission audit: {r11_audit['goNoGoStatus']} "
            f"(r10_immutability={r11_audit['r10Immutability']['status']}, "
            f"evidence={r11_audit['evidenceIntegrity']['verified']}/{r11_audit['evidenceIntegrity']['total']})"
        )
        r10_failed = r10_manifest["overallStatus"] != "PASS" or r11_audit["overallStatus"] != "PASS"

    sim_failed = (
        sim_results["overallStatus"] != "PASS"
        or sync_out["overallStatus"] != "PASS"
        or res_metrics["overallStatus"] != "PASS"
        or smoke_report["overallStatus"] != "PASS"
        or not reg_ok
        or r10_failed
    )
    sys.exit(1 if failures or dash_summary["overallStatus"] != "PASS" or sim_failed else 0)


if __name__ == "__main__":
    main()
