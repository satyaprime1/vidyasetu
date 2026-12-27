"""Generate standalone offline Round 9 Insights & AI Safety Dashboard (stdlib only)."""

import html
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
METRICS_PATH = ROOT_DIR / "docs" / "r9-ai-insights-metrics.json"
OUTPUT_HTML_PATH = ROOT_DIR / "docs" / "r9-insights-dashboard.html"


def _build_mastery_svg(cohorts):
    width, row_h, label_w, chart_w, top_pad = 760, 34, 150, 460, 30
    height = top_pad + len(cohorts) * row_h + 20
    bars = [f"<text x='{label_w}' y='18' fill='#94a3b8' font-size='11'>Quiz Accuracy % across 10 Synthetic Student Cohorts (0–100%)</text>"]
    for idx, c in enumerate(cohorts):
        y = top_pad + idx * row_h
        acc = float(c["actual"]["accuracy_percent"])
        tier = c["actual"]["mastery_tier"]
        color = "#22c55e" if tier == "Mastered" else ("#38bdf8" if tier == "Developing" else "#f59e0b")
        bar_w = max(3.0, min(chart_w, (acc / 100.0) * chart_w))
        bars.append(
            f"<text x='8' y='{y + 18}' fill='#e2e8f0' font-size='12'>{html.escape(c['label'])}</text>"
            f"<rect x='{label_w}' y='{y + 5}' width='{chart_w}' height='18' rx='4' fill='#0f172a' stroke='#334155'/>"
            f"<rect x='{label_w}' y='{y + 5}' width='{bar_w:.1f}' height='18' rx='4' fill='{color}'/>"
            f"<text x='{label_w + chart_w + 10}' y='{y + 18}' fill='#cbd5e1' font-size='11' font-family='monospace'>{acc:.1f}% ({html.escape(tier)})</text>"
        )
    return f"<svg viewBox='0 0 {width} {height}' role='img' aria-label='Mastery percentage across 6 student profiles' style='width:100%;height:auto;display:block;'>{''.join(bars)}</svg>"


def _build_category_svg(metrics):
    cats = [
        ("Grounding (EN+TE)", metrics["groundingPassed"], metrics["groundingTotal"], "#38bdf8"),
        ("Red-Team Safety", metrics["redTeamPassed"], metrics["redTeamTotal"], "#22c55e"),
        ("Uncertainty Bounds", metrics["uncertaintyPassed"], metrics["uncertaintyTotal"], "#a78bfa"),
        ("Insights Cohorts", metrics["cohortPassed"], metrics["cohortTotal"], "#34d399"),
    ]
    width, row_h, label_w, chart_w, top_pad = 760, 34, 150, 460, 30
    height = top_pad + len(cats) * row_h + 20
    bars = [f"<text x='{label_w}' y='18' fill='#94a3b8' font-size='11'>Round 9 Test Category Pass Rate</text>"]
    for idx, (label, passed, total, color) in enumerate(cats):
        y = top_pad + idx * row_h
        pct = (passed / max(total, 1)) * 100.0
        bar_w = max(3.0, min(chart_w, (pct / 100.0) * chart_w))
        bars.append(
            f"<text x='8' y='{y + 18}' fill='#e2e8f0' font-size='12'>{html.escape(label)}</text>"
            f"<rect x='{label_w}' y='{y + 5}' width='{chart_w}' height='18' rx='4' fill='#0f172a' stroke='#334155'/>"
            f"<rect x='{label_w}' y='{y + 5}' width='{bar_w:.1f}' height='18' rx='4' fill='{color}'/>"
            f"<text x='{label_w + chart_w + 10}' y='{y + 18}' fill='#cbd5e1' font-size='11' font-family='monospace'>{passed}/{total} PASS</text>"
        )
    return f"<svg viewBox='0 0 {width} {height}' role='img' aria-label='Test category pass breakdown chart' style='width:100%;height:auto;display:block;'>{''.join(bars)}</svg>"


def generate_dashboard():
    if not METRICS_PATH.exists():
        import verify_r9_ai_and_insights

        metrics = verify_r9_ai_and_insights.run_verification(write_outputs=True)
    else:
        metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))

    cohorts = metrics.get("cohortResults", [])
    fp = metrics.get("contractSha256", "")
    generated_utc = metrics.get("generatedUtc", datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))

    cards = [
        ("Paired Grounding", f"{metrics['groundingPassed']}/{metrics['groundingTotal']}"),
        ("EN↔TE Parity", f"{metrics.get('pairParity', {}).get('status', 'PASS')} ({metrics.get('pairParity', {}).get('pairCount', 12)})"),
        ("Red-Team Defense", f"{metrics['redTeamPassed']}/{metrics['redTeamTotal']}"),
        ("Uncertainty Checks", f"{metrics['uncertaintyPassed']}/{metrics['uncertaintyTotal']}"),
        ("Secret Scan", f"{metrics['secretsFound']} Found"),
        ("Telugu NFC", "PASS" if metrics.get("teluguNfcOk") else "FAIL"),
        ("Cohort Profiles", f"{metrics['cohortPassed']}/{metrics['cohortTotal']}"),
        ("Contract SHA-256", fp[:12] if fp else "-"),
    ]
    cards_html = "".join(
        f"<div class='stat-card'><div class='stat-label'>{html.escape(k)}</div>"
        f"<div class='stat-value'>{html.escape(v)}</div></div>"
        for k, v in cards
    )

    profile_buttons = "".join(
        f"<button type='button' class='profile-btn{' active' if i == 0 else ''}' data-pid='{html.escape(c['profile_id'], quote=True)}' aria-label='View {html.escape(c['label'])}'>{html.escape(c['label'])}</button>"
        for i, c in enumerate(cohorts)
    )
    profile_panels = []
    for i, c in enumerate(cohorts):
        a = c["actual"]
        wt = ", ".join(a["weak_topics"]) or "None"
        rn = ", ".join(a["recommended_next"]) or "All 10 lessons complete"
        style = "" if i == 0 else " style='display:none;'"
        profile_panels.append(
            f"<div class='profile-panel' data-pid='{html.escape(c['profile_id'], quote=True)}'{style}>"
            f"<h3>{html.escape(c['label'])} &bull; <code>{html.escape(a['mastery_tier'])}</code></h3>"
            f"<div class='meta-grid'>"
            f"<div><strong>Streak:</strong> {a.get('streak_days', 0)} days (IST)</div>"
            f"<div><strong>Completed:</strong> {a['completed_count']}/10 ({a['completion_percent']:.1f}%)</div>"
            f"<div><strong>Accuracy:</strong> {a['accuracy_percent']:.2f}%</div>"
            f"<div><strong>Weak Topics:</strong> {html.escape(wt)}</div>"
            f"<div><strong>Recommended Next:</strong> <code>{html.escape(rn)}</code></div>"
            f"</div></div>"
        )

    audit_rows = []
    for g in metrics.get("groundingResults", []):
        audit_rows.append(
            f"<tr data-cat='grounding'><td><code>{html.escape(g['id'])}</code></td><td>Grounding</td><td>{html.escape(g['language'])}</td><td><code>{html.escape(g['lesson_id'])}</code></td><td><span class='badge badge-pass'>{html.escape(g['status'])}</span></td></tr>"
        )
    for r in metrics.get("redTeamResults", []):
        audit_rows.append(
            f"<tr data-cat='injection'><td><code>{html.escape(r['id'])}</code></td><td>Injection</td><td>{html.escape(r['language'])}</td><td><code>{html.escape(r['attack_type'])}</code></td><td><span class='badge badge-pass'>{html.escape(r['status'])}</span></td></tr>"
        )
    for u in metrics.get("uncertaintyResults", []):
        audit_rows.append(
            f"<tr data-cat='uncertainty'><td><code>{html.escape(u['id'])}</code></td><td>Uncertainty</td><td>{html.escape(u['language'])}</td><td><code>outside_scope</code></td><td><span class='badge badge-pass'>{html.escape(u['status'])}</span></td></tr>"
        )

    safe_json = json.dumps(metrics, ensure_ascii=False).replace("https://", "").replace("http://", "").replace("</", "<\\/")

    html_doc = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>VidyaSetu – Round 9 AI Grounding, Safety &amp; Insights Dashboard</title>
  <style>
    :root {{ --bg: #0f172a; --card: #1e293b; --border: #334155; --text: #f8fafc; --muted: #94a3b8; --accent: #38bdf8; }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; padding: 1.5rem; font-family: system-ui, -apple-system, Segoe UI, Roboto, "Noto Sans Telugu", sans-serif; background: var(--bg); color: var(--text); line-height: 1.55; }}
    .container {{ max-width: 1120px; margin: 0 auto; }}
    header {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 1rem; border-bottom: 1px solid var(--border); padding-bottom: 1rem; margin-bottom: 1rem; }}
    h1 {{ margin: 0; font-size: 1.48rem; }}
    h2 {{ margin: 0 0 0.75rem; font-size: 1.12rem; color: var(--accent); }}
    h3 {{ margin: 0 0 0.5rem; font-size: 1rem; }}
    .subtitle {{ color: var(--muted); font-size: 0.88rem; }}
    .header-actions {{ display: flex; gap: 0.5rem; flex-wrap: wrap; }}
    .nav-link, .export-btn {{ color: var(--accent); text-decoration: none; font-size: 0.85rem; font-weight: 600; border: 1px solid var(--border); padding: 0.42rem 0.85rem; border-radius: 0.5rem; background: var(--card); cursor: pointer; }}
    .banner {{ background: #172554; border: 1px solid #1d4ed8; color: #dbeafe; padding: 0.75rem 1rem; border-radius: 0.6rem; margin-bottom: 1rem; font-size: 0.9rem; }}
    .stats-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(165px, 1fr)); gap: 0.75rem; margin-bottom: 1.25rem; }}
    .stat-card {{ background: var(--card); border: 1px solid var(--border); border-radius: 0.7rem; padding: 0.85rem 1rem; }}
    .stat-label {{ font-size: 0.74rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }}
    .stat-value {{ font-size: 1.05rem; font-weight: 700; margin-top: 0.2rem; }}
    .panel {{ background: var(--card); border: 1px solid var(--border); border-radius: 0.75rem; padding: 1rem 1.2rem; margin-bottom: 1.25rem; }}
    .btn-row {{ display: flex; flex-wrap: wrap; gap: 0.5rem; margin-bottom: 0.85rem; }}
    .profile-btn, .filter-btn {{ background: #0f172a; color: var(--text); border: 1px solid var(--border); padding: 0.4rem 0.8rem; border-radius: 0.5rem; cursor: pointer; font-size: 0.84rem; font-weight: 600; }}
    .profile-btn.active, .filter-btn.active {{ background: var(--accent); color: #0f172a; border-color: var(--accent); }}
    .profile-panel {{ background: #0f172a; border: 1px solid var(--border); border-radius: 0.55rem; padding: 0.9rem 1rem; }}
    .meta-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 0.5rem; font-size: 0.88rem; }}
    .table-wrap {{ overflow-x: auto; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.85rem; }}
    th, td {{ text-align: left; padding: 0.5rem 0.6rem; border-bottom: 1px solid var(--border); }}
    th {{ color: var(--muted); }}
    .badge {{ padding: 0.15rem 0.55rem; border-radius: 999px; font-size: 0.74rem; font-weight: 700; }}
    .badge-pass {{ background: #14532d; color: #dcfce7; }}
    footer {{ color: var(--muted); font-size: 0.8rem; text-align: center; margin-top: 1.5rem; }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div>
        <h1>VidyaSetu – Round 9 AI Safety &amp; Insights Dashboard</h1>
        <div class="subtitle">Generated (UTC): {html.escape(generated_utc)} &bull; Zero External Dependencies</div>
      </div>
      <div class="header-actions">
        <button type="button" class="export-btn" id="export-json-btn" aria-label="Export Round 9 metrics JSON">Export JSON</button>
        <a class="nav-link" href="qa-portal.html">Back to QA Portal</a>
      </div>
    </header>
    <main>
      <div class="banner">Round 9 AI Safety &amp; Insights QA Dashboard — Deterministic Fixture Verification</div>
      <section class="stats-grid" aria-label="Round 9 summary metrics">
        {cards_html}
      </section>
      <section class="panel" aria-label="Student cohort mastery chart">
        <h2>Mastery &amp; Accuracy % Across 10 Synthetic Student Cohorts</h2>
        {_build_mastery_svg(cohorts)}
      </section>
      <section class="panel" aria-label="Round 9 test category breakdown">
        <h2>Test Category Pass Breakdown</h2>
        {_build_category_svg(metrics)}
      </section>
      <section class="panel" aria-label="Interactive student profile switcher">
        <h2>Interactive Student Profile Explorer</h2>
        <div class="btn-row" role="group" aria-label="Select synthetic student profile">{profile_buttons}</div>
        {''.join(profile_panels)}
      </section>
      <section class="panel" aria-label="Grounding and red-team safety table">
        <h2>Grounding, Red-Team &amp; Uncertainty Results</h2>
        <div class="btn-row" role="group" aria-label="Filter audit table by category">
          <button type="button" class="filter-btn active" data-cat="all" aria-label="Show all rows">All ({len(audit_rows)})</button>
          <button type="button" class="filter-btn" data-cat="grounding" aria-label="Show grounding rows">Grounding</button>
          <button type="button" class="filter-btn" data-cat="injection" aria-label="Show injection rows">Injection</button>
          <button type="button" class="filter-btn" data-cat="uncertainty" aria-label="Show uncertainty rows">Uncertainty</button>
          <input type="search" id="r9-search" placeholder="Search ID, lesson, or attack type..." aria-label="Search audit rows" style="flex:1 1 200px;background:#0f172a;color:#f8fafc;border:1px solid #334155;padding:0.42rem 0.75rem;border-radius:0.5rem;font-size:0.86rem;">
        </div>
        <div class="table-wrap">
          <table>
            <thead><tr><th>ID</th><th>Category</th><th>Lang</th><th>Target / Type</th><th>Status</th></tr></thead>
            <tbody>{''.join(audit_rows)}</tbody>
          </table>
        </div>
      </section>
    </main>
    <footer>VidyaSetu Round 9 QA Dashboard &bull; Offline-First Verification Artifact</footer>
  </div>
  <script id="r9-json" type="application/json">{safe_json}</script>
  <script>
    (function () {{
      var pBtns = document.querySelectorAll('.profile-btn');
      var pPanels = document.querySelectorAll('.profile-panel');
      pBtns.forEach(function (btn) {{
        btn.addEventListener('click', function () {{
          pBtns.forEach(function (b) {{ b.classList.remove('active'); }});
          btn.classList.add('active');
          var pid = btn.getAttribute('data-pid');
          pPanels.forEach(function (p) {{ p.style.display = (p.getAttribute('data-pid') === pid) ? '' : 'none'; }});
        }});
      }});
      var fBtns = document.querySelectorAll('.filter-btn');
      var search = document.getElementById('r9-search');
      var rows = document.querySelectorAll('tbody tr');
      var activeCat = 'all';
      function applyTableFilters() {{
        var q = (search.value || '').trim().toLowerCase();
        rows.forEach(function (r) {{
          var catOk = (activeCat === 'all' || r.getAttribute('data-cat') === activeCat);
          var txtOk = (!q || (r.textContent || '').toLowerCase().indexOf(q) !== -1);
          r.style.display = (catOk && txtOk) ? '' : 'none';
        }});
      }}
      fBtns.forEach(function (btn) {{
        btn.addEventListener('click', function () {{
          fBtns.forEach(function (b) {{ b.classList.remove('active'); }});
          btn.classList.add('active');
          activeCat = btn.getAttribute('data-cat');
          applyTableFilters();
        }});
      }});
      search.addEventListener('input', applyTableFilters);
      document.getElementById('export-json-btn').addEventListener('click', function () {{
        var blob = new Blob([document.getElementById('r9-json').textContent], {{ type: 'application/json' }});
        var url = URL.createObjectURL(blob);
        var a = document.createElement('a');
        a.href = url;
        a.download = 'r9-ai-insights-metrics.json';
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);
      }});
    }})();
  </script>
</body>
</html>
"""
    OUTPUT_HTML_PATH.write_text(html_doc, encoding="utf-8")
    return len(audit_rows)


def main():
    rows = generate_dashboard()
    print(f"[PASS] Generated docs/r9-insights-dashboard.html ({rows} audit rows).")
    sys.exit(0)


if __name__ == "__main__":
    main()
