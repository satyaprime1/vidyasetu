"""Generate final offline Round 7 Conflict Timeline Viewer HTML with inline SVG charts."""

import html
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
METRICS_JSON_PATH = ROOT_DIR / "docs" / "r7-sync-metrics.json"
VIEWER_HTML_PATH = ROOT_DIR / "docs" / "r7-conflict-timeline.html"


def render_svg_bars(items, max_val, fill_color="#38bdf8"):
    """Render a pure inline SVG horizontal bar chart (zero external deps)."""
    row_h = 30
    height = max(40, len(items) * row_h + 10)
    bars = []
    for idx, (label, val, suffix) in enumerate(items):
        y = idx * row_h + 8
        width = int((val / max_val) * 220) if max_val > 0 else 0
        bars.append(
            f"<text x='0' y='{y + 15}' fill='#cbd5e1' font-size='12' font-family='ui-monospace, monospace'>{html.escape(label)}</text>"
            f"<rect x='155' y='{y + 3}' width='{max(4, width)}' height='16' rx='4' fill='{fill_color}' />"
            f"<text x='{163 + max(4, width)}' y='{y + 15}' fill='#f8fafc' font-size='12'>{html.escape(suffix)}</text>"
        )
    return f"<svg viewBox='0 0 460 {height}' width='100%' role='img' aria-label='Horizontal bar chart'>{''.join(bars)}</svg>"


def generate_viewer():
    if not METRICS_JSON_PATH.exists():
        import verify_r7_conflict_sync

        data = verify_r7_conflict_sync.run_certification()
    else:
        data = json.loads(METRICS_JSON_PATH.read_text(encoding="utf-8"))

    timeline = data.get("timeline", [])
    dead_letter = data.get("deadLetter", [])

    # Inline SVG chart 1: Network profile event counts
    prof_counts = data.get("networkProfileCounts", {})
    prof_items = [(k, v, f"{v} events") for k, v in sorted(prof_counts.items())]
    max_prof = max((v for _, v, _ in prof_items), default=1)
    prof_svg = render_svg_bars(prof_items, max_prof, "#38bdf8")

    # Inline SVG chart 2: HTTP 429/503 Retry/Backoff delays
    retry_attempts = data.get("retrySchedule", [])
    retry_items = [
        (f"Try #{a['attempt']} ({a['httpStatus']})", max(0.2, a["backoffSeconds"]), f"{a['backoffSeconds']}s wait")
        for a in retry_attempts
    ]
    max_retry = max((a["backoffSeconds"] for a in retry_attempts), default=1) or 1
    retry_svg = render_svg_bars(retry_items, max_retry, "#22c55e")

    rows_html = []
    for idx, t in enumerate(timeline, start=1):
        out = t["outcome"]
        prof = t.get("networkProfile", "unknown")
        pill = {
            "ACCEPTED": "pill-pass",
            "DEDUPLICATED": "pill-dup",
            "CONFLICT": "pill-warn",
            "DEAD_LETTER": "pill-fail",
        }.get(out, "pill-dup")
        search_blob = html.escape(
            f"{t['eventId']} {t['lessonId']} {prof} {t['rule']} {t['detail']}".casefold(),
            quote=True,
        )
        diff_str = ""
        if "beforeStatus" in t and "afterStatus" in t:
            diff_str = f" [{t['beforeStatus']} &rarr; {t['afterStatus']}]"
        rows_html.append(
            f"<tr data-outcome='{html.escape(out, quote=True)}' "
            f"data-profile='{html.escape(prof, quote=True)}' data-search='{search_blob}'>"
            f"<td>#{idx}</td>"
            f"<td><code>{html.escape(t['eventId'])}</code></td>"
            f"<td><code>{html.escape(prof)}</code></td>"
            f"<td><span class='pill {pill}'>{html.escape(out)}</span></td>"
            f"<td><code>{html.escape(t['rule'])}</code> {html.escape(t['detail'])}{diff_str}</td>"
            "</tr>"
        )

    dl_rows_html = "".join(
        f"<tr><td><code>{html.escape(d['eventId'])}</code></td>"
        f"<td><code>{html.escape(d['rule'])}</code></td>"
        f"<td>{html.escape(d['detail'])}</td></tr>"
        for d in dead_letter
    )

    export_payload = json.dumps(
        {k: v for k, v in data.items() if k != "timeline"},
        ensure_ascii=False,
    ).replace("<", "\\u003c")

    crdt_ok = data.get("idempotencyPass") and data.get("commutativityPass") and data.get("associativityPass")
    crdt_badge = "Idempotent · Commutative · Associative" if crdt_ok else "CRDT Check Failed"

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>VidyaSetu – Round 7 Sync QA Timeline Viewer</title>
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
    .container {{ max-width: 1140px; margin: 0 auto; }}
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
    h2 {{ margin: 0 0 0.65rem; font-size: 1rem; color: var(--accent); }}
    .subtitle {{ color: var(--muted); font-size: 0.9rem; }}
    .nav-actions {{ display: flex; gap: 0.55rem; flex-wrap: wrap; }}
    .nav-link {{
      color: var(--accent);
      text-decoration: none;
      border: 1px solid var(--border);
      padding: 0.45rem 0.85rem;
      border-radius: 0.5rem;
      font-size: 0.85rem;
      background: var(--card);
      cursor: pointer;
    }}
    .banner {{
      background: #172554;
      border: 1px solid #1d4ed8;
      color: #dbeafe;
      padding: 0.75rem 1rem;
      border-radius: 0.6rem;
      margin-bottom: 0.85rem;
      font-size: 0.9rem;
    }}
    .hash-banner {{
      background: #14532d;
      border: 1px solid #22c55e;
      color: #dcfce7;
      padding: 0.75rem 1rem;
      border-radius: 0.6rem;
      margin-bottom: 1.2rem;
      font-size: 0.86rem;
      word-break: break-all;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
      gap: 0.8rem;
      margin-bottom: 1.2rem;
    }}
    .charts-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
      gap: 1rem;
      margin-bottom: 1.2rem;
    }}
    .card {{ background: var(--card); border: 1px solid var(--border); border-radius: 0.75rem; padding: 0.85rem 1rem; }}
    .label {{ color: var(--muted); font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.04em; }}
    .value {{ font-size: 1.25rem; font-weight: 700; color: var(--accent); margin-top: 0.2rem; }}
    .controls {{ display: flex; flex-wrap: wrap; gap: 0.5rem; margin-bottom: 0.85rem; align-items: center; }}
    .filter-btn {{
      background: var(--card);
      color: var(--text);
      border: 1px solid var(--border);
      padding: 0.42rem 0.75rem;
      border-radius: 0.5rem;
      cursor: pointer;
      font-weight: 600;
      font-size: 0.82rem;
    }}
    .filter-btn.active {{ background: var(--accent); color: #0f172a; border-color: var(--accent); }}
    .search-input {{
      flex: 1 1 210px;
      background: var(--card);
      color: var(--text);
      border: 1px solid var(--border);
      padding: 0.48rem 0.8rem;
      border-radius: 0.5rem;
      font-size: 0.88rem;
    }}
    .table-wrap {{ overflow-x: auto; background: var(--card); border: 1px solid var(--border); border-radius: 0.75rem; margin-bottom: 1.2rem; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.84rem; text-align: left; }}
    th, td {{ padding: 0.6rem 0.75rem; border-bottom: 1px solid var(--border); vertical-align: top; }}
    th {{ color: var(--muted); font-size: 0.74rem; text-transform: uppercase; }}
    tr:last-child td {{ border-bottom: none; }}
    details {{ background: var(--card); border: 1px solid var(--border); border-radius: 0.75rem; padding: 0.85rem 1rem; }}
    summary {{ cursor: pointer; font-weight: 700; color: var(--accent); }}
    .pill {{ padding: 0.14rem 0.5rem; border-radius: 999px; font-size: 0.71rem; font-weight: 700; white-space: nowrap; }}
    .pill-pass {{ background: #14532d; color: #bbf7d0; }}
    .pill-dup {{ background: #334155; color: #e2e8f0; }}
    .pill-warn {{ background: #78350f; color: #fde68a; }}
    .pill-fail {{ background: #7f1d1d; color: #fecaca; }}
    code {{ font-family: ui-monospace, SFMono-Regular, Consolas, monospace; font-size: 0.84em; }}
    footer {{ color: var(--muted); font-size: 0.8rem; margin-top: 1.5rem; text-align: center; }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div>
        <h1>VidyaSetu – Round 7 Sync QA Timeline Viewer</h1>
        <div class="subtitle">Generated (UTC): {html.escape(data['generatedAtUtc'])} &bull; {data['eventsTested']} Timeline Steps</div>
      </div>
      <div class="nav-actions">
        <button type="button" class="nav-link" onclick="exportSummary()">Export JSON Report</button>
        <a class="nav-link" href="qa-portal.html">&larr; QA Portal</a>
      </div>
    </header>

    <div class="banner">
      <strong>Round 7 Sync QA Timeline Viewer — Deterministic Fixture Simulation:</strong>
      100-seed CRDT convergence, Telugu NFC normalization, HTTP 429/503 Retry-After, and checkpoint recovery. Zero external URLs.
    </div>

    <div class="hash-banner">
      <strong>SHA-256 Convergence Proof:</strong> <code>{html.escape(data['convergenceHash'])}</code> &bull;
      <strong>{data['convergenceSeedsPassed']}/100 Seeds Converged</strong> &bull;
      <strong>CRDT Laws:</strong> {html.escape(crdt_badge)}
    </div>

    <main>
      <div class="grid">
        <div class="card"><div class="label">Events Tested</div><div class="value">{data['eventsTested']}</div></div>
        <div class="card"><div class="label">Accepted</div><div class="value">{data.get('acceptedCount', 0)}</div></div>
        <div class="card"><div class="label">Deduplicated</div><div class="value">{data['deduplicatedCount']}</div></div>
        <div class="card"><div class="label">Conflicts</div><div class="value">{data['conflictsResolved']}</div></div>
        <div class="card"><div class="label">Dead-Letter</div><div class="value">{data['deadLetterCount']}</div></div>
        <div class="card"><div class="label">NFC Normalized</div><div class="value">{'PASS' if data.get('nfcNormalizedPass') else 'FAIL'}</div></div>
        <div class="card"><div class="label">Checkpoint</div><div class="value">{'PASS' if data.get('checkpointRecoveryPass') else 'FAIL'}</div></div>
        <div class="card"><div class="label">Backpressure</div><div class="value">{html.escape(data.get('backpressure', {}).get('status', 'N/A'))}</div></div>
      </div>

      <div class="charts-grid">
        <div class="card">
          <h2>Outcome Events by Network Fault Profile</h2>
          {prof_svg}
        </div>
        <div class="card">
          <h2>Simulated HTTP 429 / 503 Retry-After Schedule</h2>
          {retry_svg}
        </div>
      </div>

      <div class="controls">
        <button type="button" class="filter-btn out-btn active" onclick="setOutcome('ALL', this)">All ({len(timeline)})</button>
        <button type="button" class="filter-btn out-btn" onclick="setOutcome('ACCEPTED', this)">Accepted</button>
        <button type="button" class="filter-btn out-btn" onclick="setOutcome('DEDUPLICATED', this)">Deduplicated</button>
        <button type="button" class="filter-btn out-btn" onclick="setOutcome('CONFLICT', this)">Conflict</button>
        <button type="button" class="filter-btn out-btn" onclick="setOutcome('DEAD_LETTER', this)">Dead-Letter</button>
      </div>
      <div class="controls">
        <button type="button" class="filter-btn prof-btn active" onclick="setProfile('ALL', this)">All Profiles</button>
        <button type="button" class="filter-btn prof-btn" onclick="setProfile('village_2g_flap', this)">village_2g_flap</button>
        <button type="button" class="filter-btn prof-btn" onclick="setProfile('mid_tunnel_cutoff', this)">mid_tunnel_cutoff</button>
        <button type="button" class="filter-btn prof-btn" onclick="setProfile('proxy_replay_storm', this)">proxy_replay_storm</button>
        <input id="searchBox" class="search-input" type="search" aria-label="Search timeline events" placeholder="Search event ID, rule, or detail..." oninput="applyFilters()">
      </div>

      <div class="table-wrap">
        <table>
          <thead>
            <tr><th>#</th><th>Event ID</th><th>Network Profile</th><th>Outcome</th><th>Resolution Rule / State Diff</th></tr>
          </thead>
          <tbody>
            {''.join(rows_html)}
          </tbody>
        </table>
      </div>

      <details>
        <summary>Dead-Letter Diagnostics ({len(dead_letter)} isolated records)</summary>
        <table style="margin-top:0.75rem;">
          <thead><tr><th>Event ID</th><th>Reason Code</th><th>Detail</th></tr></thead>
          <tbody>{dl_rows_html}</tbody>
        </table>
      </details>
    </main>

    <footer>Team HEXO ELITE | Round 7 Final-Hour Sync QA by Sai Harshini Eemani</footer>
  </div>

  <script>
    var curOutcome = 'ALL';
    var curProfile = 'ALL';
    var reportSummary = {export_payload};
    function setOutcome(val, btn) {{
      curOutcome = val;
      var btns = document.querySelectorAll('.out-btn');
      for (var i = 0; i < btns.length; i++) btns[i].classList.remove('active');
      btn.classList.add('active');
      applyFilters();
    }}
    function setProfile(val, btn) {{
      curProfile = val;
      var btns = document.querySelectorAll('.prof-btn');
      for (var i = 0; i < btns.length; i++) btns[i].classList.remove('active');
      btn.classList.add('active');
      applyFilters();
    }}
    function applyFilters() {{
      var q = document.getElementById('searchBox').value.trim().toLowerCase();
      var rows = document.querySelectorAll('tbody tr[data-outcome]');
      for (var j = 0; j < rows.length; j++) {{
        var r = rows[j];
        var okOut = (curOutcome === 'ALL' || r.getAttribute('data-outcome') === curOutcome);
        var okProf = (curProfile === 'ALL' || r.getAttribute('data-profile') === curProfile);
        var okQ = (!q || r.getAttribute('data-search').indexOf(q) !== -1);
        r.style.display = (okOut && okProf && okQ) ? '' : 'none';
      }}
    }}
    function exportSummary() {{
      var blob = new Blob([JSON.stringify(reportSummary, null, 2)], {{type: 'application/json'}});
      var a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = 'r7-sync-summary.json';
      a.click();
    }}
  </script>
</body>
</html>
"""
    VIEWER_HTML_PATH.write_text(html_doc, encoding="utf-8")
    return len(timeline)


def main():
    n = generate_viewer()
    print(f"[PASS] R7 conflict timeline viewer generated: {VIEWER_HTML_PATH.relative_to(ROOT_DIR)} ({n} steps, 0 external URLs).")
    sys.exit(0)


if __name__ == "__main__":
    main()
