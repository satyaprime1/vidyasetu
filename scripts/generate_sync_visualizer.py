"""Generate a standalone offline Sync QA Visualizer HTML page."""

import html
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
TRACE_JSON_PATH = ROOT_DIR / "docs" / "sync-simulation-trace.json"
VISUALIZER_HTML_PATH = ROOT_DIR / "docs" / "sync-qa-visualizer.html"


def generate_visualizer():
    """Render docs/sync-qa-visualizer.html from docs/sync-simulation-trace.json."""
    if not TRACE_JSON_PATH.exists():
        import simulate_sync_engine_qa

        data = simulate_sync_engine_qa.run_simulation()
    else:
        data = json.loads(TRACE_JSON_PATH.read_text(encoding="utf-8"))

    sm = data["summary"]
    rows_html = []
    for row in data["trace"]:
        outcome = row["outcome"]
        pill_cls = {
            "ACCEPTED": "pill-pass",
            "DEDUPLICATED": "pill-dup",
            "CONFLICT_RESOLVED": "pill-warn",
            "REJECTED": "pill-fail",
        }.get(outcome, "pill-dup")
        rows_html.append(
            f"<tr data-outcome='{html.escape(outcome, quote=True)}'>"
            f"<td><code>{html.escape(row['batchId'])}</code></td>"
            f"<td><code>{html.escape(row['eventId'])}</code></td>"
            f"<td><code>{html.escape(row['lessonId'])}</code></td>"
            f"<td>{html.escape(row['timestampUtc'])}</td>"
            f"<td>#{row['attempt']}</td>"
            f"<td><span class='pill {pill_cls}'>{html.escape(outcome)}</span></td>"
            f"<td><code>{html.escape(row['reasonCode'])}</code> {html.escape(row['detail'])}</td>"
            "</tr>"
        )

    badge_bg = "#166534" if data["overallStatus"] == "PASS" else "#991b1b"
    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>VidyaSetu – Offline Sync QA Visualizer</title>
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
      line-height: 1.5;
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
    h1 {{ margin: 0; font-size: 1.45rem; }}
    .subtitle {{ color: var(--muted); font-size: 0.9rem; }}
    .header-actions {{ display: flex; gap: 0.65rem; align-items: center; flex-wrap: wrap; }}
    .nav-link {{
      color: var(--accent);
      text-decoration: none;
      border: 1px solid var(--border);
      padding: 0.4rem 0.85rem;
      border-radius: 0.5rem;
      font-size: 0.85rem;
      background: var(--card);
    }}
    .overall-badge {{ background: {badge_bg}; color: #fff; padding: 0.35rem 0.85rem; border-radius: 999px; font-weight: 700; font-size: 0.85rem; }}
    .banner {{
      background: #172554;
      border: 1px solid #1d4ed8;
      color: #dbeafe;
      padding: 0.75rem 1rem;
      border-radius: 0.6rem;
      margin-bottom: 1.25rem;
      font-size: 0.9rem;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(165px, 1fr));
      gap: 0.9rem;
      margin-bottom: 1.25rem;
    }}
    .card {{ background: var(--card); border: 1px solid var(--border); border-radius: 0.75rem; padding: 0.9rem 1rem; }}
    .label {{ color: var(--muted); font-size: 0.76rem; text-transform: uppercase; letter-spacing: 0.04em; }}
    .value {{ font-size: 1.45rem; font-weight: 700; color: var(--accent); margin-top: 0.2rem; }}
    .controls {{ display: flex; flex-wrap: wrap; gap: 0.55rem; margin-bottom: 1rem; }}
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
    .table-wrap {{ overflow-x: auto; background: var(--card); border: 1px solid var(--border); border-radius: 0.75rem; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.85rem; text-align: left; }}
    th, td {{ padding: 0.65rem 0.8rem; border-bottom: 1px solid var(--border); vertical-align: top; }}
    th {{ color: var(--muted); font-size: 0.75rem; text-transform: uppercase; }}
    tr:last-child td {{ border-bottom: none; }}
    .pill {{ padding: 0.15rem 0.5rem; border-radius: 999px; font-size: 0.72rem; font-weight: 700; white-space: nowrap; }}
    .pill-pass {{ background: #14532d; color: #bbf7d0; }}
    .pill-dup {{ background: #334155; color: #e2e8f0; }}
    .pill-warn {{ background: #78350f; color: #fde68a; }}
    .pill-fail {{ background: #7f1d1d; color: #fecaca; }}
    code {{ font-family: ui-monospace, SFMono-Regular, Consolas, monospace; font-size: 0.85em; }}
    footer {{ color: var(--muted); font-size: 0.8rem; margin-top: 1.5rem; text-align: center; }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div>
        <h1>VidyaSetu – Offline Sync QA Visualizer</h1>
        <div class="subtitle">Generated (UTC): {html.escape(data['generatedAtUtc'])} &bull; {data['batchCount']} Batches &bull; {sm['totalTraceRows']} Trace Rows</div>
      </div>
      <div class="header-actions">
        <a class="nav-link" href="qa-dashboard.html">&larr; QA Dashboard</a>
        <span class="overall-badge">{html.escape(data['overallStatus'])}</span>
      </div>
    </header>

    <div class="banner">
      <strong>Illustrative QA Simulation — Not Production Backend:</strong>
      Reconciliation trace generated from <code>sample_data/sync_stress_scenarios.json</code>.
      Works 100% offline with zero external dependencies.
    </div>

    <div class="grid">
      <div class="card"><div class="label">Total Queued</div><div class="value">{data['totalQueuedEvents']}</div></div>
      <div class="card"><div class="label">Accepted</div><div class="value">{sm['accepted']}</div></div>
      <div class="card"><div class="label">Deduplicated</div><div class="value">{sm['deduplicated']}</div></div>
      <div class="card"><div class="label">Conflicted / Merged</div><div class="value">{sm['conflicted']}</div></div>
      <div class="card"><div class="label">Rejected (Dead-Letter)</div><div class="value">{sm['rejected']}</div></div>
      <div class="card"><div class="label">Sync Integrity</div><div class="value">{html.escape(data['overallStatus'])}</div></div>
    </div>

    <div class="controls">
      <button type="button" class="filter-btn active" onclick="filterOutcome('ALL', this)">All ({sm['totalTraceRows']})</button>
      <button type="button" class="filter-btn" onclick="filterOutcome('ACCEPTED', this)">Accepted ({sm['accepted']})</button>
      <button type="button" class="filter-btn" onclick="filterOutcome('DEDUPLICATED', this)">Deduplicated ({sm['deduplicated']})</button>
      <button type="button" class="filter-btn" onclick="filterOutcome('CONFLICT_RESOLVED', this)">Conflict Resolved ({sm['conflicted']})</button>
      <button type="button" class="filter-btn" onclick="filterOutcome('REJECTED', this)">Rejected ({sm['rejected']})</button>
    </div>

    <div class="table-wrap">
      <table>
        <thead>
          <tr><th>Batch</th><th>Event ID</th><th>Lesson ID</th><th>Timestamp (UTC)</th><th>Try</th><th>Outcome</th><th>Detail</th></tr>
        </thead>
        <tbody>
          {''.join(rows_html)}
        </tbody>
      </table>
    </div>

    <footer>Team HEXO ELITE | Sync Stress QA by Sai Harshini Eemani</footer>
  </div>

  <script>
    function filterOutcome(outcome, btn) {{
      var btns = document.querySelectorAll('.filter-btn');
      for (var i = 0; i < btns.length; i++) btns[i].classList.remove('active');
      btn.classList.add('active');
      var rows = document.querySelectorAll('tbody tr');
      for (var j = 0; j < rows.length; j++) {{
        var r = rows[j];
        r.style.display = (outcome === 'ALL' || r.getAttribute('data-outcome') === outcome) ? '' : 'none';
      }}
    }}
  </script>
</body>
</html>
"""
    VISUALIZER_HTML_PATH.write_text(html_doc, encoding="utf-8")
    return sm["totalTraceRows"]


def main():
    rows = generate_visualizer()
    print(f"[PASS] Sync QA Visualizer generated: {VISUALIZER_HTML_PATH.relative_to(ROOT_DIR)} ({rows} trace rows, 0 external URLs).")
    sys.exit(0)


if __name__ == "__main__":
    main()
