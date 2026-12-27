"""Generate a single Unified Offline QA Portal Hub at docs/qa-portal.html."""

import html
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT_DIR / "docs"
PORTAL_HTML_PATH = DOCS_DIR / "qa-portal.html"
SUMMARY_JSON_PATH = DOCS_DIR / "qa-summary.json"
RESILIENCE_JSON_PATH = DOCS_DIR / "resilience-check-metrics.json"

PORTAL_ITEMS = [
    ("r10-judge-command-center.html", "Interactive Tools", "R10 Judge Command Center", "Final release freeze banner, R1–R10 progress bar & one-click demo hub."),
    ("r11-judge-qa-cheatsheet.html", "Interactive Tools", "R11 Judge Q&A Pitch Cockpit", "24 Q&A cards across 10 categories, SVG chart, keyboard shortcuts & timer."),
    ("qa-dashboard.html", "Interactive Tools", "QA Dashboard", "Pass/fail summary, content quality, and low-bandwidth bundle metrics."),
    ("content-preview.html", "Interactive Tools", "Content & Quiz Previewer", "Browse all 10 EN/TE lessons with live search and interactive MCQ checks."),
    ("study-packet.html", "Interactive Tools", "Flashcards & Study Packet", "76 bilingual flip-cards plus printable Class 8 summary sheets."),
    ("student-progress-demo.html", "Interactive Tools", "Student Progress Demo", "Visual simulated progress bars, Telugu notes, attempt math, and dedup log."),
    ("sync-qa-visualizer.html", "Interactive Tools", "Sync QA Visualizer", "Filterable trace of 50 conflict-safe sync reconciliation rows."),
    ("ai-fallback-qa-simulator.html", "Interactive Tools", "AI-Fallback QA Simulator", "Inspector for 30 grounded Q&A, offline fallback, and safety scenarios."),
    ("bilingual-glossary.html", "Interactive Tools", "Bilingual Curriculum Glossary", "Searchable EN/TE glossary extracted from all 10 Class 8 lessons."),
    ("r7-conflict-timeline.html", "Interactive Tools", "R7 Conflict Timeline Viewer", "Interactive timeline of replay bursts, conflicts, dead-letter & 100-seed hash."),
    ("r8-integration-dashboard.html", "Interactive Tools", "R8 Integration Scorecard", "Loopback/live HTTP contract parity, SVG latency chart & CORS/UTF-8 checks."),
    ("r9-insights-dashboard.html", "Interactive Tools", "R9 AI Safety & Insights Dashboard", "24 paired grounding, 16 red-team, 8 uncertainty & 10 IST cohort profiles."),
    ("a11y-performance-report.md", "Reports & Metrics", "A11y & Performance Report", "HTML accessibility audit, Telugu font readiness, gzip savings & 2G/3G times."),
    ("api-smoke-test-report.md", "Reports & Metrics", "API Smoke-Test Report", "Dry-run & live-ready contract verification for all 6 core backend endpoints."),
    ("r6-integration-report.md", "Reports & Metrics", "Round 6 E2E Integration Report", "5-module integration readiness, schema-drift check, and bug triage table."),
    ("pwa-readiness-report.md", "Reports & Metrics", "PWA & SW Readiness Report", "Manifest installability & Service Worker static hygiene audit."),
    ("qa-regression-diff.md", "Reports & Metrics", "QA Regression Diff", "Baseline vs. current check count, bundle size, and Unicode diff."),
    ("r7-sync-qa-report.md", "Reports & Metrics", "Round 7 Conflict-Safe Sync Report", "5x replay, mid-batch resume, multi-device, clock-skew & UTF-8 certification."),
    ("r8-live-integration-report.md", "Reports & Metrics", "Round 8 Live Integration Report", "TCP/IP HTTP status parity, latency, CORS/UTF-8 & live re-run command."),
    ("r9-ai-insights-report.md", "Reports & Metrics", "Round 9 AI Safety & Insights Report", "Grounding matrix, red-team safety, secret scan & 6-profile insights parity."),
    ("r10-final-qa-certificate.md", "Reports & Metrics", "Round 10 Final QA Certificate", "Tamper-proof SHA-256 release manifest, R1–R10 scorecard & commands."),
    ("r11-submission-readiness.md", "Reports & Metrics", "Round 11 Submission Readiness", "Clean-room ZIP extraction audit, link integrity & Go/No-Go scorecard."),
    ("r10-judge-demo-runbook.md", "Demo Guides", "Round 10 3-Min Judge Runbook", "Click-by-click demo script, 5 judge Q&As & offline Wi-Fi fallback."),
    ("resilience-check-report.md", "Reports & Metrics", "Mutation Resilience Report", "Controlled defect-injection results proving validators catch real bugs."),
    ("latest-qa-report.md", "Reports & Metrics", "Latest Automated QA Report", "Full raw outputs from all validators and unit test suites."),
    ("e2e-simulation-report.md", "Reports & Metrics", "E2E Journey Simulation", "Offline-to-online student journey simulation and invariant checks."),
    ("sync-qa-report.md", "Reports & Metrics", "Sync Stress QA Report", "Summary of 45-event duplicate, clock-skew, and dead-letter stress test."),
    ("ai-qa-evaluation-report.md", "Reports & Metrics", "AI QA Evaluation Report", "Grounded EN/TE, fallback, and safety scenario coverage report."),
    ("bilingual-content-audit.md", "Reports & Metrics", "Bilingual Content Audit", "Class 8 EN/TE scientific & math accuracy and payload review."),
    ("judge-qa-evidence-pack.md", "Demo Guides", "Judge QA Evidence Pack", "1-page verified QA summary for the final hackathon pitch."),
    ("demo-and-testing-runbook.md", "Demo Guides", "Demo & Testing Runbook", "Step-by-step live demo script and Wi-Fi/AI fallback plan."),
    ("qa-handoff-guide.md", "Demo Guides", "Team QA Handoff Guide", "Quick integration instructions for Satya, Charan, and Nihitha."),
    ("qa-test-matrix.md", "Demo Guides", "147-Case QA Test Matrix", "Full end-to-end test matrix mapped to requirements and owners."),
    ("traceability-matrix.md", "Demo Guides", "Requirement Traceability", "Maps every FR/NFR requirement to test IDs and validation status."),
    ("accessibility-usability-checklist.md", "Demo Guides", "Accessibility Checklist", "Mobile 360px, Telugu typography, contrast, keyboard, and ARIA checks."),
    ("known-risks-and-mitigations.md", "Demo Guides", "Known Risks & Mitigations", "Top 10 hackathon demo risks and pre-judging checks."),
    ("bug-report-template.md", "Demo Guides", "Bug Report Template", "Standardized defect report template with network state and severity."),
]


def generate_portal():
    """Render docs/qa-portal.html linking only to artifacts that actually exist in docs/."""
    summary = {}
    if SUMMARY_JSON_PATH.exists():
        summary = json.loads(SUMMARY_JSON_PATH.read_text(encoding="utf-8"))
    resilience = {}
    if RESILIENCE_JSON_PATH.exists():
        resilience = json.loads(RESILIENCE_JSON_PATH.read_text(encoding="utf-8"))

    existing_items = [item for item in PORTAL_ITEMS if (DOCS_DIR / item[0]).exists()]
    generated_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    cards_html = []
    for fname, category, title, desc in existing_items:
        search_blob = html.escape(f"{title} {desc} {fname} {category}".casefold(), quote=True)
        cat_attr = html.escape(category, quote=True)
        cards_html.append(
            f"<a class='portal-card' href='{html.escape(fname, quote=True)}' "
            f"data-cat='{cat_attr}' data-search='{search_blob}'>"
            f"<span class='badge'>{html.escape(category)}</span>"
            f"<h3>{html.escape(title)}</h3>"
            f"<p>{html.escape(desc)}</p>"
            f"<code>docs/{html.escape(fname)}</code>"
            f"</a>"
        )

    checks_pill = f"{summary.get('checksPassed', 0)}/{summary.get('checksTotal', 0)} Checks"
    res_pill = f"{resilience.get('passedChecks', 0)}/{resilience.get('totalChecks', 0)} Resilience"
    bundle_kb = summary.get("sampleDataMetrics", {}).get("coreBundleKB", 0)

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>VidyaSetu – Unified Offline QA Portal</title>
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
      font-family: system-ui, -apple-system, Segoe UI, Roboto, "Noto Sans Telugu", sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.55;
    }}
    .container {{ max-width: 1120px; margin: 0 auto; }}
    header {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 1rem;
      border-bottom: 1px solid var(--border);
      padding-bottom: 1rem;
      margin-bottom: 1rem;
    }}
    h1 {{ margin: 0; font-size: 1.55rem; }}
    .subtitle {{ color: var(--muted); font-size: 0.9rem; }}
    .pills {{ display: flex; flex-wrap: wrap; gap: 0.5rem; }}
    .stat-pill {{
      background: #14532d;
      color: #dcfce7;
      padding: 0.3rem 0.75rem;
      border-radius: 999px;
      font-size: 0.8rem;
      font-weight: 700;
    }}
    .banner {{
      background: #172554;
      border: 1px solid #1d4ed8;
      color: #dbeafe;
      padding: 0.75rem 1rem;
      border-radius: 0.6rem;
      margin-bottom: 1rem;
      font-size: 0.9rem;
    }}
    .controls {{ display: flex; flex-wrap: wrap; gap: 0.6rem; margin-bottom: 1.25rem; align-items: center; }}
    .filter-btn {{
      background: var(--card);
      color: var(--text);
      border: 1px solid var(--border);
      padding: 0.45rem 0.8rem;
      border-radius: 0.5rem;
      cursor: pointer;
      font-weight: 600;
      font-size: 0.85rem;
    }}
    .filter-btn.active {{ background: var(--accent); color: #0f172a; border-color: var(--accent); }}
    .search-input {{
      flex: 1 1 220px;
      background: var(--card);
      color: var(--text);
      border: 1px solid var(--border);
      padding: 0.5rem 0.8rem;
      border-radius: 0.5rem;
      font-size: 0.9rem;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
      gap: 1rem;
    }}
    .portal-card {{
      display: flex;
      flex-direction: column;
      gap: 0.4rem;
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 0.75rem;
      padding: 1rem 1.1rem;
      text-decoration: none;
      color: var(--text);
      transition: border-color 0.15s ease;
    }}
    .portal-card:hover, .portal-card:focus-visible {{ border-color: var(--accent); outline: none; }}
    .portal-card h3 {{ margin: 0.2rem 0 0; font-size: 1.05rem; color: var(--accent); }}
    .portal-card p {{ margin: 0; font-size: 0.88rem; color: #e2e8f0; }}
    .portal-card code {{ margin-top: auto; color: var(--muted); font-size: 0.78rem; }}
    .badge {{
      align-self: flex-start;
      background: #334155;
      color: #e2e8f0;
      padding: 0.15rem 0.5rem;
      border-radius: 999px;
      font-size: 0.72rem;
      font-weight: 600;
    }}
    footer {{ color: var(--muted); font-size: 0.8rem; margin-top: 1.75rem; text-align: center; }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div>
        <h1>VidyaSetu – Unified Offline QA Portal</h1>
        <div class="subtitle">{len(existing_items)} Verified QA Artifacts &bull; Generated (UTC): {html.escape(generated_utc)}</div>
      </div>
      <div class="pills">
        <span class="stat-pill">{html.escape(checks_pill)}</span>
        <span class="stat-pill">{html.escape(res_pill)}</span>
        <span class="stat-pill">{bundle_kb:.2f} KB Core</span>
      </div>
    </header>

    <div class="banner">
      <strong>QA &amp; Judge Demo Portal:</strong> Self-contained offline hub built from illustrative sample data
      and automated QA checks by Team HEXO ELITE. Zero external URLs or CDN dependencies.
    </div>

    <div class="controls">
      <button type="button" class="filter-btn active" onclick="setCat('ALL', this)">All ({len(existing_items)})</button>
      <button type="button" class="filter-btn" onclick="setCat('Interactive Tools', this)">Interactive Tools</button>
      <button type="button" class="filter-btn" onclick="setCat('Reports & Metrics', this)">Reports &amp; Metrics</button>
      <button type="button" class="filter-btn" onclick="setCat('Demo Guides', this)">Demo Guides</button>
      <input id="searchBox" class="search-input" type="search" aria-label="Search QA portal artifacts" placeholder="Search tools, reports, or guides..." oninput="applyFilters()">
    </div>

    <main class="grid">
      {''.join(cards_html)}
    </main>

    <footer>Team HEXO ELITE | Offline QA Portal by Sai Harshini Eemani</footer>
  </div>

  <script>
    var activeCat = 'ALL';
    function setCat(cat, btn) {{
      activeCat = cat;
      var btns = document.querySelectorAll('.filter-btn');
      for (var i = 0; i < btns.length; i++) btns[i].classList.remove('active');
      btn.classList.add('active');
      applyFilters();
    }}
    function applyFilters() {{
      var q = document.getElementById('searchBox').value.trim().toLowerCase();
      var cards = document.querySelectorAll('.portal-card');
      for (var i = 0; i < cards.length; i++) {{
        var c = cards[i];
        var okCat = (activeCat === 'ALL') || (c.getAttribute('data-cat') === activeCat);
        var okQ = (!q) || (c.getAttribute('data-search').indexOf(q) !== -1);
        c.style.display = (okCat && okQ) ? '' : 'none';
      }}
    }}
  </script>
</body>
</html>
"""
    PORTAL_HTML_PATH.write_text(html_doc, encoding="utf-8")
    return len(existing_items)


def main():
    count = generate_portal()
    print(f"[PASS] QA Portal generated: {PORTAL_HTML_PATH.relative_to(ROOT_DIR)} ({count} verified links, 0 external URLs).")
    sys.exit(0)


if __name__ == "__main__":
    main()
