"""Generate a single-file offline HTML QA Dashboard and JSON summary for VidyaSetu."""

import html
import json
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SAMPLE_DATA_DIR = ROOT_DIR / "sample_data"
SCRIPTS_DIR = ROOT_DIR / "scripts"
TESTS_DIR = ROOT_DIR / "tests"
DASHBOARD_HTML_PATH = ROOT_DIR / "docs" / "qa-dashboard.html"
SUMMARY_JSON_PATH = ROOT_DIR / "docs" / "qa-summary.json"

METRICS_CONTENT_PATH = ROOT_DIR / "docs" / "content-quality-metrics.json"
QA_MATRIX_PATH = ROOT_DIR / "docs" / "qa-test-matrix.md"
PROGRESS_TEST_PATH = ROOT_DIR / "tests" / "test_progress_persistence.py"

CORE_BUDGET_BYTES = 500 * 1024
EXTERNAL_URL_RE = re.compile(r"https?://", re.IGNORECASE)
TELUGU_UNICODE_RE = re.compile(r"[\u0C00-\u0C7F]")

VALIDATOR_SCRIPTS = (
    "validate_lessons.py",
    "validate_quizzes.py",
    "audit_offline_readiness.py",
    "audit_content_quality.py",
    "validate_progress_state.py",
    "audit_ai_eval_bank.py",
    "audit_a11y_and_performance.py",
    "validate_e2e_integration.py",
    "audit_pwa_readiness.py",
    "verify_r7_conflict_sync.py",
)


def run_subprocess_check(name, command):
    """Run a QA validator or unittest command and return structured result."""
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
    summary_line = combined.splitlines()[0] if combined else "(no output)"
    if name.startswith("Unit Tests:") and combined:
        for line in reversed(combined.splitlines()):
            if line.startswith("Ran "):
                summary_line = line
                break
    return {
        "name": name,
        "status": "PASS" if proc.returncode == 0 else "FAIL",
        "returncode": proc.returncode,
        "durationSeconds": round(elapsed, 3),
        "details": summary_line,
    }


def collect_sample_data_metrics():
    """Inspect all sample_data/*.json files for counts, sizes, Telugu Unicode, and URLs."""
    files_info = []
    total_bytes = 0
    core_bytes = 0
    external_urls_found = 0
    lessons_en = lessons_te = 0
    quizzes_en = quizzes_te = 0
    offline_scenarios_count = 0
    telugu_unicode_verified = True

    for jf in sorted(SAMPLE_DATA_DIR.glob("*.json")):
        size_bytes = jf.stat().st_size
        total_bytes += size_bytes
        if jf.name in {"lessons.json", "quizzes.json"}:
            core_bytes += size_bytes

        raw_text = jf.read_text(encoding="utf-8")
        urls = EXTERNAL_URL_RE.findall(raw_text)
        # pwa_audit_fixtures.json intentionally contains a synthetic CDN URL for negative SW defect testing
        if jf.name != "pwa_audit_fixtures.json":
            external_urls_found += len(urls)
        data = json.loads(raw_text)

        role = "Dataset"
        if "lessons" in data:
            lessons = data["lessons"]
            lessons_en = sum(1 for l in lessons if l.get("languageCode") == "en")
            lessons_te = sum(1 for l in lessons if l.get("languageCode") == "te")
            role = f"{len(lessons)} lessons ({lessons_en} EN, {lessons_te} TE)"
            for l in lessons:
                if l.get("languageCode") == "te":
                    if not TELUGU_UNICODE_RE.search(f"{l.get('title', '')} {l.get('summary', '')}"):
                        telugu_unicode_verified = False
        elif "questions" in data:
            questions = data["questions"]
            quizzes_en = sum(1 for q in questions if q.get("languageCode") == "en")
            quizzes_te = sum(1 for q in questions if q.get("languageCode") == "te")
            role = f"{len(questions)} MCQs ({quizzes_en} EN, {quizzes_te} TE)"
            for q in questions:
                if q.get("languageCode") == "te":
                    if not TELUGU_UNICODE_RE.search(f"{q.get('question', '')} {q.get('explanation', '')}"):
                        telugu_unicode_verified = False
        elif "scenarios" in data:
            offline_scenarios_count = len(data["scenarios"])
            role = f"{offline_scenarios_count} offline cache scenarios"
        elif data.get("isQaFixtureData"):
            role = "Offline/sync QA fixtures"
        elif "freshSession" in data.get("scenarios", {}):
            role = f"{len(data['scenarios'])} progress persistence scenarios"

        files_info.append(
            {
                "file": f"sample_data/{jf.name}",
                "sizeBytes": size_bytes,
                "sizeKB": round(size_bytes / 1024, 2),
                "externalUrls": len(urls),
                "role": role,
            }
        )

    qa_matrix_cases = 0
    if QA_MATRIX_PATH.exists():
        qa_matrix_cases = len(re.findall(r"`TC-\d+`", QA_MATRIX_PATH.read_text(encoding="utf-8")))

    progress_tests_count = 0
    if PROGRESS_TEST_PATH.exists():
        progress_tests_count = len(
            re.findall(r"^\s*def test_", PROGRESS_TEST_PATH.read_text(encoding="utf-8"), re.MULTILINE)
        )

    content_quality = {}
    if METRICS_CONTENT_PATH.exists():
        content_quality = json.loads(METRICS_CONTENT_PATH.read_text(encoding="utf-8"))

    return {
        "lessonsTotal": lessons_en + lessons_te,
        "lessonsEn": lessons_en,
        "lessonsTe": lessons_te,
        "quizzesTotal": quizzes_en + quizzes_te,
        "quizzesEn": quizzes_en,
        "quizzesTe": quizzes_te,
        "offlineCacheScenarios": offline_scenarios_count,
        "qaMatrixCases": qa_matrix_cases,
        "progressPersistenceTests": progress_tests_count,
        "contentQuality": content_quality,
        "coreBundleBytes": core_bytes,
        "coreBundleKB": round(core_bytes / 1024, 2),
        "coreBudgetBytes": CORE_BUDGET_BYTES,
        "withinBudget": core_bytes <= CORE_BUDGET_BYTES,
        "totalSampleDataBytes": total_bytes,
        "totalSampleDataKB": round(total_bytes / 1024, 2),
        "externalUrlsFound": external_urls_found,
        "teluguUnicodeVerified": telugu_unicode_verified,
        "files": files_info,
    }


def render_dashboard_html(summary):
    """Render a self-contained offline HTML report with inline CSS only."""
    overall = summary["overallStatus"]
    badge_bg = "#166534" if overall == "PASS" else "#991b1b"
    metrics = summary["sampleDataMetrics"]
    budget_pct = min(100.0, round((metrics["coreBundleBytes"] / metrics["coreBudgetBytes"]) * 100, 1))

    check_rows = []
    for c in summary["checks"]:
        pill_cls = "pill-pass" if c["status"] == "PASS" else "pill-fail"
        check_rows.append(
            "<tr>"
            f"<td>{html.escape(c['name'])}</td>"
            f"<td><span class='pill {pill_cls}'>{html.escape(c['status'])}</span></td>"
            f"<td>{c['durationSeconds']:.3f}s</td>"
            f"<td>{html.escape(c['details'])}</td>"
            "</tr>"
        )

    file_rows = []
    for f in metrics["files"]:
        file_rows.append(
            "<tr>"
            f"<td><code>{html.escape(f['file'])}</code></td>"
            f"<td>{f['sizeBytes']:,}</td>"
            f"<td>{f['sizeKB']:.2f} KB</td>"
            f"<td>{f['externalUrls']}</td>"
            f"<td>{html.escape(f['role'])}</td>"
            "</tr>"
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>VidyaSetu – Offline QA Dashboard</title>
  <style>
    :root {{
      --bg: #0f172a;
      --card: #1e293b;
      --border: #334155;
      --text: #f8fafc;
      --muted: #94a3b8;
      --accent: #38bdf8;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      padding: 1.5rem;
      font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
    }}
    .container {{ max-width: 1024px; margin: 0 auto; }}
    header {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 1rem;
      padding-bottom: 1rem;
      border-bottom: 1px solid var(--border);
      margin-bottom: 1.5rem;
    }}
    h1 {{ margin: 0; font-size: 1.5rem; }}
    .subtitle {{ color: var(--muted); font-size: 0.9rem; margin-top: 0.25rem; }}
    .overall-badge {{
      background: {badge_bg};
      color: #fff;
      padding: 0.4rem 0.9rem;
      border-radius: 999px;
      font-weight: 700;
      font-size: 0.9rem;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
      gap: 1rem;
      margin-bottom: 1.5rem;
    }}
    .card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 0.75rem;
      padding: 1rem;
    }}
    .metric-label {{ color: var(--muted); font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.04em; }}
    .metric-value {{ font-size: 1.5rem; font-weight: 700; margin: 0.25rem 0; color: var(--accent); }}
    .metric-sub {{ color: var(--muted); font-size: 0.85rem; }}
    section {{ margin-bottom: 1.5rem; }}
    h2 {{ font-size: 1.1rem; margin: 0 0 0.75rem; }}
    .table-wrap {{ overflow-x: auto; background: var(--card); border: 1px solid var(--border); border-radius: 0.75rem; }}
    table {{ width: 100%; border-collapse: collapse; text-align: left; font-size: 0.9rem; }}
    th, td {{ padding: 0.75rem 1rem; border-bottom: 1px solid var(--border); }}
    th {{ color: var(--muted); font-weight: 600; font-size: 0.8rem; text-transform: uppercase; }}
    tr:last-child td {{ border-bottom: none; }}
    .pill {{ padding: 0.2rem 0.55rem; border-radius: 999px; font-size: 0.75rem; font-weight: 700; }}
    .pill-pass {{ background: #14532d; color: #bbf7d0; }}
    .pill-fail {{ background: #7f1d1d; color: #fecaca; }}
    code {{ font-family: ui-monospace, SFMono-Regular, Consolas, monospace; font-size: 0.85em; }}
    footer {{ color: var(--muted); font-size: 0.8rem; margin-top: 2rem; text-align: center; }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div>
        <h1>VidyaSetu – Offline QA Dashboard</h1>
        <div class="subtitle">Generated (UTC): {html.escape(summary['generatedAtUtc'])} | 100% Self-Contained Offline Report</div>
      </div>
      <div style="display:flex; gap:0.75rem; align-items:center; flex-wrap:wrap;">
        <a href="content-preview.html" style="color:var(--accent); text-decoration:none; border:1px solid var(--border); padding:0.4rem 0.85rem; border-radius:0.5rem; font-size:0.85rem;">Content Previewer &rarr;</a>
        <a href="study-packet.html" style="color:var(--accent); text-decoration:none; border:1px solid var(--border); padding:0.4rem 0.85rem; border-radius:0.5rem; font-size:0.85rem;">Study Packet &rarr;</a>
        <a href="student-progress-demo.html" style="color:var(--accent); text-decoration:none; border:1px solid var(--border); padding:0.4rem 0.85rem; border-radius:0.5rem; font-size:0.85rem;">Progress Demo &rarr;</a>
        <a href="sync-qa-visualizer.html" style="color:var(--accent); text-decoration:none; border:1px solid var(--border); padding:0.4rem 0.85rem; border-radius:0.5rem; font-size:0.85rem;">Sync Visualizer &rarr;</a>
        <a href="ai-fallback-qa-simulator.html" style="color:var(--accent); text-decoration:none; border:1px solid var(--border); padding:0.4rem 0.85rem; border-radius:0.5rem; font-size:0.85rem;">AI Simulator &rarr;</a>
        <a href="a11y-performance-report.md" style="color:var(--accent); text-decoration:none; border:1px solid var(--border); padding:0.4rem 0.85rem; border-radius:0.5rem; font-size:0.85rem;">A11y &amp; Perf &rarr;</a>
        <span class="overall-badge">{html.escape(overall)} ({summary['checksPassed']}/{summary['checksTotal']} Checks)</span>
      </div>
    </header>

    <main>
      <div class="grid">
        <div class="card">
          <div class="metric-label">Bilingual Lessons</div>
          <div class="metric-value">{metrics['lessonsTotal']}</div>
          <div class="metric-sub">{metrics['lessonsEn']} English / {metrics['lessonsTe']} Telugu</div>
        </div>
        <div class="card">
          <div class="metric-label">Quiz Question Bank</div>
          <div class="metric-value">{metrics['quizzesTotal']}</div>
          <div class="metric-sub">{metrics['quizzesEn']} English / {metrics['quizzesTe']} Telugu</div>
        </div>
        <div class="card">
          <div class="metric-label">Offline Cache Scenarios</div>
          <div class="metric-value">{metrics['offlineCacheScenarios']}</div>
          <div class="metric-sub">Cold start, partial, corrupt, version, quota</div>
        </div>
        <div class="card">
          <div class="metric-label">Core Bundle Budget</div>
          <div class="metric-value">{metrics['coreBundleKB']:.2f} KB</div>
          <div class="metric-sub">{budget_pct}% of 500 KB budget | {metrics['externalUrlsFound']} external URLs</div>
        </div>
        <div class="card">
          <div class="metric-label">QA Test Matrix</div>
          <div class="metric-value">{metrics['qaMatrixCases']}</div>
          <div class="metric-sub">{metrics['progressPersistenceTests']} Progress Persistence unit tests</div>
        </div>
        <div class="card">
          <div class="metric-label">Content Quality Audit</div>
          <div class="metric-value">{html.escape(metrics.get('contentQuality', {}).get('overallStatus', 'N/A'))}</div>
          <div class="metric-sub">
            Max answer share: {round(metrics.get('contentQuality', {}).get('maxAnswerOptionShare', 0) * 100, 1)}% |
            Dup opts: {metrics.get('contentQuality', {}).get('duplicateOptionCount', 0)} |
            TE ratio: {metrics.get('contentQuality', {}).get('averageTeluguUnicodeRatio', 0):.3f}
          </div>
        </div>
      </div>

      <section>
        <h2>Automated Validators &amp; Unit Tests</h2>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Check</th><th>Status</th><th>Duration</th><th>Details</th></tr>
            </thead>
            <tbody>
              {''.join(check_rows)}
            </tbody>
          </table>
        </div>
      </section>

      <section>
        <h2>Sample Data &amp; Low-Bandwidth Footprint</h2>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>File</th><th>Bytes</th><th>KB</th><th>External URLs</th><th>Contents</th></tr>
            </thead>
            <tbody>
              {''.join(file_rows)}
            </tbody>
          </table>
        </div>
      </section>

      <section class="card">
        <div class="metric-label">Offline &amp; Localization Invariants</div>
        <p style="margin: 0.5rem 0 0;">
          Telugu Unicode (U+0C00–U+0C7F): <strong>{'VERIFIED' if metrics['teluguUnicodeVerified'] else 'FAILED'}</strong> |
          External Dependencies: <strong>{metrics['externalUrlsFound']}</strong> |
          Total <code>sample_data/</code> Footprint: <strong>{metrics['totalSampleDataBytes']:,} bytes ({metrics['totalSampleDataKB']:.2f} KB)</strong>
        </p>
      </section>
    </main>

    <footer>Team HEXO ELITE | QA &amp; Content Verification by Sai Harshini Eemani</footer>
  </div>
</body>
</html>
"""


def generate_dashboard(precomputed_checks=None):
    """Build docs/qa-dashboard.html and docs/qa-summary.json; return summary dict."""
    if precomputed_checks is None:
        checks = []
        for script_name in VALIDATOR_SCRIPTS:
            script_path = SCRIPTS_DIR / script_name
            if script_path.exists():
                checks.append(
                    run_subprocess_check(f"Validator: {script_name}", [sys.executable, str(script_path)])
                )
        if TESTS_DIR.exists():
            checks.append(
                run_subprocess_check(
                    "Unit Tests: tests/",
                    [sys.executable, "-B", "-m", "unittest", "discover", "-s", str(TESTS_DIR), "-v"],
                )
            )
    else:
        checks = precomputed_checks

    metrics = collect_sample_data_metrics()
    passed = sum(1 for c in checks if c["status"] == "PASS")
    failed = len(checks) - passed
    overall_ok = (
        failed == 0
        and metrics["withinBudget"]
        and metrics["externalUrlsFound"] == 0
        and metrics["teluguUnicodeVerified"]
    )

    summary = {
        "generatedAtUtc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "overallStatus": "PASS" if overall_ok else "FAIL",
        "checksTotal": len(checks),
        "checksPassed": passed,
        "checksFailed": failed,
        "checks": checks,
        "sampleDataMetrics": metrics,
    }

    SUMMARY_JSON_PATH.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    DASHBOARD_HTML_PATH.write_text(render_dashboard_html(summary), encoding="utf-8")
    return summary


def main():
    summary = generate_dashboard()
    metrics = summary["sampleDataMetrics"]
    print(f"[{summary['overallStatus']}] QA Dashboard generated: {DASHBOARD_HTML_PATH.relative_to(ROOT_DIR)}")
    print(f"[{summary['overallStatus']}] QA Summary JSON saved: {SUMMARY_JSON_PATH.relative_to(ROOT_DIR)}")
    print(
        f"Checks: {summary['checksPassed']}/{summary['checksTotal']} passed | "
        f"Core bundle: {metrics['coreBundleKB']:.2f} KB / 500 KB | "
        f"Total sample_data/: {metrics['totalSampleDataKB']:.2f} KB"
    )
    sys.exit(0 if summary["overallStatus"] == "PASS" else 1)


if __name__ == "__main__":
    main()
