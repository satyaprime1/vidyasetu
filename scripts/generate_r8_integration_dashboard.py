"""Generate standalone offline Round 8 HTTP Integration Scorecard (stdlib only)."""

import html
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
METRICS_PATH = ROOT_DIR / "docs" / "r8-integration-metrics.json"
OUTPUT_HTML_PATH = ROOT_DIR / "docs" / "r8-integration-dashboard.html"


def _build_latency_svg(results):
    """Build a pure inline SVG bar chart comparing latency (ms) vs threshold."""
    if not results:
        return "<p>No endpoint results available.</p>"
    width = 760
    row_h = 34
    label_w = 135
    chart_w = 480
    top_pad = 30
    height = top_pad + len(results) * row_h + 28
    max_val = max(
        max((r["latencyMs"] for r in results), default=1.0),
        max((min(r["thresholdMs"], 100.0) for r in results), default=10.0),
        10.0,
    )

    bars = [
        f"<text x='{label_w}' y='18' fill='#94a3b8' font-size='11'>Measured Latency (ms) — scaled to max {max_val:.1f} ms (vertical tick = threshold capped at chart edge)</text>"
    ]
    for idx, r in enumerate(results):
        y = top_pad + idx * row_h
        lat = float(r["latencyMs"])
        thr = float(r["thresholdMs"])
        bar_w = max(3.0, min(chart_w, (lat / max_val) * chart_w))
        thr_x = label_w + min(chart_w, (thr / max_val) * chart_w)
        color = "#22c55e" if r["status"] == "PASS" else ("#f59e0b" if r["status"] == "WARN" else "#ef4444")
        ep_label = html.escape(r["id"])
        bars.append(
            f"<text x='8' y='{y + 17}' fill='#e2e8f0' font-size='12' font-family='monospace'>{ep_label}</text>"
            f"<rect x='{label_w}' y='{y + 5}' width='{chart_w}' height='18' rx='4' fill='#0f172a' stroke='#334155'/>"
            f"<rect x='{label_w}' y='{y + 5}' width='{bar_w:.1f}' height='18' rx='4' fill='{color}'/>"
            f"<line x1='{thr_x:.1f}' y1='{y + 2}' x2='{thr_x:.1f}' y2='{y + 26}' stroke='#38bdf8' stroke-width='2'/>"
            f"<text x='{label_w + chart_w + 10}' y='{y + 18}' fill='#cbd5e1' font-size='11' font-family='monospace'>{lat:.2f} / {int(thr)} ms</text>"
        )

    return (
        f"<svg viewBox='0 0 {width} {height}' role='img' aria-label='Endpoint latency comparison bar chart' "
        f"style='width:100%;height:auto;display:block;'>{''.join(bars)}</svg>"
    )


def generate_dashboard():
    """Render docs/r8-integration-dashboard.html from docs/r8-integration-metrics.json."""
    if not METRICS_PATH.exists():
        import verify_r8_live_integration

        metrics = verify_r8_live_integration.run_integration_suite(mode="loopback", write_outputs=True)
    else:
        metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))

    results = metrics.get("results", [])
    mode = metrics.get("mode", "loopback")
    banner_label = (
        "Live Backend HTTP Run — Executed against teammates' Flask server"
        if mode == "live"
        else "Loopback Reference HTTP Run — Ephemeral local TCP/IP reference server (Pending Backend Merge)"
    )
    generated_utc = metrics.get("generatedUtc", datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    svg_chart = _build_latency_svg(results)

    rows_html = []
    for r in results:
        status = r["status"]
        badge_cls = "badge-pass" if status == "PASS" else ("badge-warn" if status == "WARN" else "badge-fail")
        notes = "; ".join(r.get("issues", []) + r.get("warnings", [])) or "All HTTP, UTF-8, CORS & schema checks passed."
        rows_html.append(
            f"<details class='ep-row' data-status='{html.escape(status.lower(), quote=True)}'>"
            f"<summary>"
            f"<span class='ep-id'>{html.escape(r['id'])}</span>"
            f"<span class='ep-path'>{html.escape(r['method'] + ' ' + r['path'])}</span>"
            f"<span class='ep-lat'>{r['latencyMs']:.2f} ms</span>"
            f"<span class='badge {badge_cls}'>{html.escape(status)}</span>"
            f"</summary>"
            f"<div class='ep-body'>"
            f"<p><strong>{html.escape(r['name'])}</strong></p>"
            f"<p>{html.escape(r['description'])}</p>"
            f"<div class='meta-grid'>"
            f"<div><strong>Expected Status:</strong> <code>{html.escape(str(r['expectedStatusCodes']))}</code></div>"
            f"<div><strong>Actual Status:</strong> <code>{html.escape(str(r['actualStatusCode']))}</code></div>"
            f"<div><strong>Latency Threshold:</strong> <code>{r['thresholdMs']} ms</code></div>"
            f"<div><strong>Notes:</strong> {html.escape(notes)}</div>"
            f"</div></div></details>"
        )

    cards = [
        ("Mode", mode.upper()),
        ("Endpoints Checked", str(metrics.get("totalChecks", 0))),
        ("Passed", str(metrics.get("passedChecks", 0))),
        ("Failed", str(metrics.get("failedChecks", 0))),
        ("Avg Latency", f"{metrics.get('latencyMs', {}).get('avg', 0):.2f} ms"),
        ("UTF-8 Telugu", "PASS" if metrics.get("utf8TeluguOk") else "FAIL"),
        ("Idempotency", "PASS" if metrics.get("idempotencyOk") else "FAIL"),
        ("Merge Readiness", metrics.get("mergeReadiness", "Pending")),
    ]
    cards_html = "".join(
        f"<div class='stat-card'><div class='stat-label'>{html.escape(k)}</div>"
        f"<div class='stat-value'>{html.escape(v)}</div></div>"
        for k, v in cards
    )

    html_doc = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>VidyaSetu – Round 8 Live HTTP Integration Scorecard</title>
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
    h1 {{ margin: 0; font-size: 1.5rem; }}
    h2 {{ margin: 0 0 0.75rem; font-size: 1.15rem; color: var(--accent); }}
    .subtitle {{ color: var(--muted); font-size: 0.9rem; }}
    .nav-link {{
      color: var(--accent);
      text-decoration: none;
      font-size: 0.88rem;
      font-weight: 600;
      border: 1px solid var(--border);
      padding: 0.4rem 0.8rem;
      border-radius: 0.5rem;
      background: var(--card);
    }}
    .banner {{
      background: #172554;
      border: 1px solid #1d4ed8;
      color: #dbeafe;
      padding: 0.75rem 1rem;
      border-radius: 0.6rem;
      margin-bottom: 1rem;
      font-size: 0.92rem;
      font-weight: 600;
    }}
    .stats-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 0.75rem;
      margin-bottom: 1.25rem;
    }}
    .stat-card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 0.7rem;
      padding: 0.85rem 1rem;
    }}
    .stat-label {{ font-size: 0.78rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }}
    .stat-value {{ font-size: 1.05rem; font-weight: 700; margin-top: 0.2rem; word-break: break-word; }}
    .panel {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 0.75rem;
      padding: 1rem 1.2rem;
      margin-bottom: 1.25rem;
    }}
    .filters {{ display: flex; flex-wrap: wrap; gap: 0.5rem; margin-bottom: 0.9rem; }}
    .filter-btn {{
      background: #0f172a;
      color: var(--text);
      border: 1px solid var(--border);
      padding: 0.4rem 0.85rem;
      border-radius: 0.5rem;
      cursor: pointer;
      font-weight: 600;
      font-size: 0.85rem;
    }}
    .filter-btn.active {{ background: var(--accent); color: #0f172a; border-color: var(--accent); }}
    .ep-row {{
      background: #0f172a;
      border: 1px solid var(--border);
      border-radius: 0.55rem;
      margin-bottom: 0.55rem;
      overflow: hidden;
    }}
    .ep-row summary {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 0.75rem;
      padding: 0.7rem 0.9rem;
      cursor: pointer;
      list-style: none;
    }}
    .ep-id {{ font-family: monospace; color: var(--accent); font-weight: 700; min-width: 92px; }}
    .ep-path {{ font-family: monospace; flex: 1 1 260px; font-size: 0.9rem; }}
    .ep-lat {{ font-family: monospace; color: var(--muted); font-size: 0.85rem; }}
    .ep-body {{ padding: 0.75rem 0.95rem 0.95rem; border-top: 1px solid var(--border); font-size: 0.88rem; }}
    .meta-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 0.5rem; margin-top: 0.5rem; }}
    .badge {{ padding: 0.15rem 0.55rem; border-radius: 999px; font-size: 0.75rem; font-weight: 700; }}
    .badge-pass {{ background: #14532d; color: #dcfce7; }}
    .badge-warn {{ background: #78350f; color: #fef3c7; }}
    .badge-fail {{ background: #7f1d1d; color: #fee2e2; }}
    footer {{ color: var(--muted); font-size: 0.8rem; text-align: center; margin-top: 1.5rem; }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div>
        <h1>VidyaSetu – Round 8 Live HTTP Integration Scorecard</h1>
        <div class="subtitle">Generated (UTC): {html.escape(generated_utc)} &bull; Zero External Dependencies</div>
      </div>
      <a class="nav-link" href="qa-portal.html">Back to QA Portal</a>
    </header>
    <main>
      <div class="banner">{html.escape(banner_label)}</div>
      <section class="stats-grid" aria-label="Integration summary metrics">
        {cards_html}
      </section>
      <section class="panel" aria-label="Endpoint latency chart">
        <h2>Endpoint Latency vs. Threshold (ms)</h2>
        {svg_chart}
      </section>
      <section class="panel" aria-label="Endpoint contract checks">
        <h2>Endpoint Contract Results</h2>
        <div class="filters" role="group" aria-label="Filter results by status">
          <button type="button" class="filter-btn active" data-filter="all" aria-label="Show all endpoints">All ({len(results)})</button>
          <button type="button" class="filter-btn" data-filter="pass" aria-label="Show passing endpoints">Pass</button>
          <button type="button" class="filter-btn" data-filter="warn" aria-label="Show warning endpoints">Warn</button>
          <button type="button" class="filter-btn" data-filter="fail" aria-label="Show failing endpoints">Fail</button>
        </div>
        <div id="ep-list">
          {''.join(rows_html)}
        </div>
      </section>
    </main>
    <footer>
      Illustrative Round 8 QA integration scorecard. Re-run against a live Flask server using <code>python -B scripts/verify_r8_live_integration.py --base-url localhost:5000</code> (with scheme prefix).
    </footer>
  </div>
  <script>
    (function () {{
      var buttons = document.querySelectorAll('.filter-btn');
      var rows = document.querySelectorAll('.ep-row');
      buttons.forEach(function (btn) {{
        btn.addEventListener('click', function () {{
          buttons.forEach(function (b) {{ b.classList.remove('active'); }});
          btn.classList.add('active');
          var mode = btn.getAttribute('data-filter');
          rows.forEach(function (row) {{
            row.style.display = (mode === 'all' || row.getAttribute('data-status') === mode) ? '' : 'none';
          }});
        }});
      }});
    }})();
  </script>
</body>
</html>
"""
    OUTPUT_HTML_PATH.write_text(html_doc, encoding="utf-8")
    return len(results)


def main():
    count = generate_dashboard()
    print(f"[PASS] Generated docs/r8-integration-dashboard.html ({count} endpoint rows).")
    sys.exit(0)


if __name__ == "__main__":
    main()
