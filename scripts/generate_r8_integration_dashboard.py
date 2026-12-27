"""Generate enhanced standalone offline Round 8 HTTP Integration Scorecard (stdlib only)."""

import html
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
METRICS_PATH = ROOT_DIR / "docs" / "r8-integration-metrics.json"
OUTPUT_HTML_PATH = ROOT_DIR / "docs" / "r8-integration-dashboard.html"


def _build_latency_svg(results):
    if not results:
        return "<p>No endpoint results available.</p>"
    width, row_h, label_w, chart_w, top_pad = 780, 36, 128, 480, 34
    height = top_pad + len(results) * row_h + 22
    max_val = max(max((r.get("p95Ms", r["latencyMs"]) for r in results), default=1.0), 10.0)
    bars = [
        f"<text x='{label_w}' y='18' fill='#94a3b8' font-size='11'>Grouped Latency Bars: p50 (sky) vs p95 (green/amber) — scaled to max {max_val:.1f} ms</text>"
    ]
    for idx, r in enumerate(results):
        y = top_pad + idx * row_h
        p50 = float(r.get("p50Ms", r["latencyMs"]))
        p95 = float(r.get("p95Ms", r["latencyMs"]))
        budget = float(r.get("p95BudgetMs", r["thresholdMs"]))
        w50 = max(3.0, min(chart_w, (p50 / max_val) * chart_w))
        w95 = max(3.0, min(chart_w, (p95 / max_val) * chart_w))
        p95_color = "#22c55e" if p95 <= budget else "#f59e0b"
        bars.append(
            f"<text x='8' y='{y + 19}' fill='#e2e8f0' font-size='11.5' font-family='monospace'>{html.escape(r['id'])}</text>"
            f"<rect x='{label_w}' y='{y + 3}' width='{chart_w}' height='10' rx='3' fill='#0f172a' stroke='#334155'/>"
            f"<rect x='{label_w}' y='{y + 3}' width='{w50:.1f}' height='10' rx='3' fill='#38bdf8'/>"
            f"<rect x='{label_w}' y='{y + 16}' width='{chart_w}' height='10' rx='3' fill='#0f172a' stroke='#334155'/>"
            f"<rect x='{label_w}' y='{y + 16}' width='{w95:.1f}' height='10' rx='3' fill='{p95_color}'/>"
            f"<text x='{label_w + chart_w + 10}' y='{y + 19}' fill='#cbd5e1' font-size='10.5' font-family='monospace'>p50={p50:.1f} / p95={p95:.1f} ms</text>"
        )
    return f"<svg viewBox='0 0 {width} {height}' role='img' aria-label='Endpoint p50 and p95 latency comparison chart' style='width:100%;height:auto;display:block;'>{''.join(bars)}</svg>"


def _build_wire_svg(results):
    if not results:
        return "<p>No wire payload metrics available.</p>"
    width, row_h, label_w, chart_w, top_pad = 780, 34, 128, 480, 34
    height = top_pad + len(results) * row_h + 22
    max_kb = max(max((r.get("rawBytes", 0) / 1024.0 for r in results), default=0.1), 1.0)
    bars = [
        f"<text x='{label_w}' y='18' fill='#94a3b8' font-size='11'>Wire Size: Raw KB (purple) vs Gzipped KB (emerald) — scaled to max {max_kb:.1f} KB</text>"
    ]
    for idx, r in enumerate(results):
        y = top_pad + idx * row_h
        raw_kb = r.get("rawBytes", 0) / 1024.0
        gz_kb = r.get("gzipBytes", 0) / 1024.0
        w_raw = max(2.0, min(chart_w, (raw_kb / max_kb) * chart_w))
        w_gz = max(2.0, min(chart_w, (gz_kb / max_kb) * chart_w))
        bars.append(
            f"<text x='8' y='{y + 18}' fill='#e2e8f0' font-size='11.5' font-family='monospace'>{html.escape(r['id'])}</text>"
            f"<rect x='{label_w}' y='{y + 3}' width='{chart_w}' height='10' rx='3' fill='#0f172a' stroke='#334155'/>"
            f"<rect x='{label_w}' y='{y + 3}' width='{w_raw:.1f}' height='10' rx='3' fill='#a78bfa'/>"
            f"<rect x='{label_w}' y='{y + 16}' width='{chart_w}' height='10' rx='3' fill='#0f172a' stroke='#334155'/>"
            f"<rect x='{label_w}' y='{y + 16}' width='{w_gz:.1f}' height='10' rx='3' fill='#34d399'/>"
            f"<text x='{label_w + chart_w + 10}' y='{y + 18}' fill='#cbd5e1' font-size='10.5' font-family='monospace'>{raw_kb:.2f} / {gz_kb:.2f} KB</text>"
        )
    return f"<svg viewBox='0 0 {width} {height}' role='img' aria-label='Endpoint uncompressed vs gzipped wire size chart' style='width:100%;height:auto;display:block;'>{''.join(bars)}</svg>"


def _strip_scheme(val):
    return str(val).replace("https://", "").replace("http://", "")


def generate_dashboard():
    if not METRICS_PATH.exists():
        import verify_r8_live_integration

        metrics = verify_r8_live_integration.run_integration_suite(mode="loopback", write_outputs=True)
    else:
        metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))

    results = metrics.get("results", [])
    burst = metrics.get("concurrentBurst", {})
    tenant = metrics.get("tenantIsolation", {})
    tamper = metrics.get("tamperedReplay", {})
    etag = metrics.get("etagGzipCheck", {})
    drift = metrics.get("loopbackComparison", {"status": "BASELINE", "diffs": []})
    restart = metrics.get("restartDurability", {})
    retry = metrics.get("retryRecovery", {})
    journey = metrics.get("journeyStrip", [])
    headers_list = metrics.get("headerMatrix", [])
    fp = metrics.get("contractFingerprintSha256", "")
    mode = metrics.get("mode", "loopback")
    banner_label = (
        "Live Backend HTTP Run — Executed against teammates' Flask server"
        if mode == "live"
        else "Loopback Reference HTTP Run — Ephemeral local TCP/IP ThreadingHTTPServer (Pending Backend Merge)"
    )
    generated_utc = metrics.get("generatedUtc", datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    latency_svg = _build_latency_svg(results)
    wire_svg = _build_wire_svg(results)

    burst_label = f"{burst.get('accepted', 0)}/{burst.get('workers', 16)} Mutated"
    etag_label = f"{etag.get('status', 'SKIP')} ({etag.get('savedBytes', 0):,} B saved)"
    cards = [
        ("Endpoints Checked", str(metrics.get("totalChecks", 0))),
        ("Passed", str(metrics.get("passedChecks", 0))),
        ("Failed", str(metrics.get("failedChecks", 0))),
        ("p50 Latency", f"{metrics.get('latencyMs', {}).get('p50', 0):.2f} ms"),
        ("p95 Latency", f"{metrics.get('latencyMs', {}).get('p95', 0):.2f} ms"),
        ("Concurrent Idempotency", burst_label),
        ("Tenant Isolation", tenant.get("status", "SKIPPED")),
        ("Tamper-Replay Guard", tamper.get("status", "SKIPPED")),
        ("ETag / 304 Savings", etag_label),
        ("Restart Durability", restart.get("status", "SKIPPED")),
        ("UTF-8 Telugu", "PASS" if metrics.get("utf8TeluguOk") else "FAIL"),
        ("Merge Readiness", metrics.get("mergeReadiness", "Pending")),
    ]
    drift_items = "".join(f"<li>{html.escape(d)}</li>" for d in drift.get("diffs", [])) or "<li>Zero schema or contract drift detected against baseline.</li>"
    cards_html = "".join(
        f"<div class='stat-card'><div class='stat-label'>{html.escape(k)}</div>"
        f"<div class='stat-value'>{html.escape(v)}</div></div>"
        for k, v in cards
    )

    journey_html = "".join(
        f"<div class='j-step {'j-pass' if s['status'] in ('PASS', 'WARN') else 'j-fail'}'>"
        f"<span class='j-num'>{s['step']}</span>"
        f"<span class='j-lbl'>{html.escape(s['label'])}</span>"
        f"<span class='j-st'>{html.escape(s['status'])}</span></div>"
        for s in journey
    )

    header_rows_html = "".join(
        f"<tr><td><code>{html.escape(h['id'])}</code></td>"
        f"<td><code>{html.escape(h['endpoint'])}</code></td>"
        f"<td><code>{html.escape(h['contentType'])}</code></td>"
        f"<td><code>{html.escape(_strip_scheme(h['allowOrigin']))}</code></td>"
        f"<td><code>{html.escape(h['nosniff'])}</code></td></tr>"
        for h in headers_list
    )

    rows_html = []
    for r in results:
        status = r["status"]
        badge_cls = "badge-pass" if status == "PASS" else ("badge-warn" if status == "WARN" else "badge-fail")
        notes = "; ".join(r.get("issues", []) + r.get("warnings", [])) or "All HTTP, UTF-8, CORS, security, wire & schema checks passed."
        search_blob = html.escape(f"{r['id']} {r['name']} {r['method']} {r['path']} {r['category']} {notes}".casefold(), quote=True)
        rows_html.append(
            f"<details class='ep-row' data-status='{html.escape(status.lower(), quote=True)}' data-search='{search_blob}'>"
            f"<summary>"
            f"<span class='ep-id'>{html.escape(r['id'])}</span>"
            f"<span class='ep-path'>{html.escape(r['method'] + ' ' + r['path'])}</span>"
            f"<span class='ep-lat'>{r.get('gzipBytes', 0):,} B gz &bull; p95: {r.get('p95Ms', r['latencyMs']):.1f} ms</span>"
            f"<span class='badge {badge_cls}'>{html.escape(status)}</span>"
            f"</summary>"
            f"<div class='ep-body'>"
            f"<p><strong>{html.escape(r['name'])}</strong></p>"
            f"<p>{html.escape(r['description'])}</p>"
            f"<div class='meta-grid'>"
            f"<div><strong>Expected / Actual Status:</strong> <code>{html.escape(str(r['expectedStatusCodes']))} / {html.escape(str(r['actualStatusCode']))}</code></div>"
            f"<div><strong>p50 / p95 / Budget:</strong> <code>{r.get('p50Ms', 0):.2f} / {r.get('p95Ms', 0):.2f} / {r.get('p95BudgetMs', r['thresholdMs'])} ms</code></div>"
            f"<div><strong>Raw / Gzip (2G / 3G):</strong> <code>{r.get('rawBytes', 0):,} / {r.get('gzipBytes', 0):,} B ({r.get('slow2gSec', 0):.3f}s / {r.get('regular3gSec', 0):.3f}s)</code></div>"
            f"<div><strong>Notes:</strong> {html.escape(notes)}</div>"
            f"</div></div></details>"
        )

    safe_export_json = (
        json.dumps(metrics, ensure_ascii=False)
        .replace("https://", "")
        .replace("http://", "")
        .replace("</", "<\\/")
    )

    html_doc = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>VidyaSetu – Round 8 Enhanced HTTP Integration Scorecard</title>
  <style>
    :root {{ --bg: #0f172a; --card: #1e293b; --border: #334155; --text: #f8fafc; --muted: #94a3b8; --accent: #38bdf8; }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; padding: 1.5rem; font-family: system-ui, -apple-system, Segoe UI, Roboto, "Noto Sans Telugu", sans-serif; background: var(--bg); color: var(--text); line-height: 1.55; }}
    .container {{ max-width: 1160px; margin: 0 auto; }}
    header {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 1rem; border-bottom: 1px solid var(--border); padding-bottom: 1rem; margin-bottom: 1rem; }}
    h1 {{ margin: 0; font-size: 1.5rem; }}
    h2 {{ margin: 0 0 0.75rem; font-size: 1.12rem; color: var(--accent); }}
    .subtitle {{ color: var(--muted); font-size: 0.88rem; }}
    .fp-badge {{ display: inline-block; margin-top: 0.35rem; background: #0f172a; border: 1px solid var(--border); border-radius: 0.45rem; padding: 0.2rem 0.55rem; font-size: 0.75rem; font-family: monospace; color: #7dd3fc; word-break: break-all; }}
    .header-actions {{ display: flex; gap: 0.5rem; flex-wrap: wrap; }}
    .nav-link, .export-btn {{ color: var(--accent); text-decoration: none; font-size: 0.85rem; font-weight: 600; border: 1px solid var(--border); padding: 0.42rem 0.85rem; border-radius: 0.5rem; background: var(--card); cursor: pointer; }}
    .banner {{ background: #172554; border: 1px solid #1d4ed8; color: #dbeafe; padding: 0.75rem 1rem; border-radius: 0.6rem; margin-bottom: 1rem; font-size: 0.92rem; font-weight: 600; }}
    .stats-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); gap: 0.75rem; margin-bottom: 1.25rem; }}
    .stat-card {{ background: var(--card); border: 1px solid var(--border); border-radius: 0.7rem; padding: 0.85rem 1rem; }}
    .stat-label {{ font-size: 0.74rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }}
    .stat-value {{ font-size: 1rem; font-weight: 700; margin-top: 0.2rem; word-break: break-word; }}
    .panel {{ background: var(--card); border: 1px solid var(--border); border-radius: 0.75rem; padding: 1rem 1.2rem; margin-bottom: 1.25rem; }}
    .journey-strip {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 0.6rem; }}
    .j-step {{ display: flex; align-items: center; justify-content: space-between; gap: 0.35rem; padding: 0.55rem 0.75rem; border-radius: 0.55rem; border: 1px solid var(--border); background: #0f172a; font-size: 0.85rem; }}
    .j-pass {{ border-color: #16a34a; }}
    .j-fail {{ border-color: #dc2626; }}
    .j-num {{ background: #334155; color: #f8fafc; border-radius: 999px; width: 21px; height: 21px; display: inline-flex; align-items: center; justify-content: center; font-size: 0.72rem; font-weight: 700; }}
    .j-lbl {{ flex: 1; font-weight: 600; }}
    .j-st {{ font-size: 0.72rem; font-weight: 700; color: #86efac; }}
    .controls {{ display: flex; flex-wrap: wrap; gap: 0.5rem; margin-bottom: 0.9rem; align-items: center; }}
    .filter-btn {{ background: #0f172a; color: var(--text); border: 1px solid var(--border); padding: 0.4rem 0.8rem; border-radius: 0.5rem; cursor: pointer; font-weight: 600; font-size: 0.84rem; }}
    .filter-btn.active {{ background: var(--accent); color: #0f172a; border-color: var(--accent); }}
    .search-input {{ flex: 1 1 200px; background: #0f172a; color: var(--text); border: 1px solid var(--border); padding: 0.45rem 0.75rem; border-radius: 0.5rem; font-size: 0.88rem; }}
    .ep-row {{ background: #0f172a; border: 1px solid var(--border); border-radius: 0.55rem; margin-bottom: 0.55rem; overflow: hidden; }}
    .ep-row summary {{ display: flex; flex-wrap: wrap; align-items: center; gap: 0.75rem; padding: 0.7rem 0.9rem; cursor: pointer; list-style: none; }}
    .ep-id {{ font-family: monospace; color: var(--accent); font-weight: 700; min-width: 92px; }}
    .ep-path {{ font-family: monospace; flex: 1 1 240px; font-size: 0.88rem; }}
    .ep-lat {{ font-family: monospace; color: var(--muted); font-size: 0.82rem; }}
    .ep-body {{ padding: 0.75rem 0.95rem 0.95rem; border-top: 1px solid var(--border); font-size: 0.88rem; }}
    .meta-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 0.5rem; margin-top: 0.5rem; }}
    .table-wrap {{ overflow-x: auto; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.82rem; }}
    th, td {{ text-align: left; padding: 0.5rem 0.6rem; border-bottom: 1px solid var(--border); }}
    th {{ color: var(--muted); font-weight: 600; }}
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
        <h1>VidyaSetu – Round 8 Enhanced HTTP Integration Scorecard</h1>
        <div class="subtitle">Generated (UTC): {html.escape(generated_utc)} &bull; Zero External Dependencies</div>
        <div class="fp-badge">Contract SHA-256: {html.escape(fp)}</div>
      </div>
      <div class="header-actions">
        <button type="button" class="export-btn" id="export-json-btn" aria-label="Export metrics JSON file">Export JSON</button>
        <a class="nav-link" href="qa-portal.html">Back to QA Portal</a>
      </div>
    </header>
    <main>
      <div class="banner">{html.escape(banner_label)}</div>
      <section class="stats-grid" aria-label="Integration summary metrics">
        {cards_html}
      </section>
      <section class="panel" aria-label="Stateful student journey and restart durability">
        <h2>Stateful 6-Step Journey &amp; Restart Durability Strip</h2>
        <div class="journey-strip">{journey_html}</div>
      </section>
      <section class="panel" aria-label="Endpoint p50 and p95 latency chart">
        <h2>Endpoint p50 vs. p95 Latency (ms)</h2>
        {latency_svg}
      </section>
      <section class="panel" aria-label="Endpoint wire payload size chart">
        <h2>Uncompressed vs. Gzipped Wire Payload Sizes (KB)</h2>
        {wire_svg}
      </section>
      <section class="panel" aria-label="Endpoint contract checks">
        <h2>Endpoint Contract Results</h2>
        <div class="controls">
          <button type="button" class="filter-btn active" data-filter="all" aria-label="Show all endpoints">All ({len(results)})</button>
          <button type="button" class="filter-btn" data-filter="pass" aria-label="Show passing endpoints">Pass</button>
          <button type="button" class="filter-btn" data-filter="warn" aria-label="Show warning endpoints">Warn</button>
          <button type="button" class="filter-btn" data-filter="fail" aria-label="Show failing endpoints">Fail</button>
          <input type="search" class="search-input" id="ep-search" placeholder="Search endpoint, ID, or notes..." aria-label="Search endpoint checks">
        </div>
        <div id="ep-list">
          {''.join(rows_html)}
        </div>
      </section>
      <section class="panel" aria-label="Live versus loopback drift diff">
        <h2>Live-vs-Loopback Drift Diff ({html.escape(drift.get('status', 'BASELINE'))})</h2>
        <ul>{drift_items}</ul>
      </section>
      <section class="panel" aria-label="CORS and security header matrix">
        <h2>CORS &amp; Security Header Matrix</h2>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Case</th><th>Endpoint</th><th>Content-Type</th><th>Access-Control-Allow-Origin</th><th>X-Content-Type-Options</th></tr></thead>
            <tbody>{header_rows_html}</tbody>
          </table>
        </div>
      </section>
    </main>
    <footer>
      Illustrative Round 8 QA integration scorecard. Re-run against a live Flask server using <code>python -B scripts/verify_r8_live_integration.py --base-url localhost:5000</code> (with scheme prefix).
    </footer>
  </div>
  <script id="metrics-payload" type="application/json">{safe_export_json}</script>
  <script>
    (function () {{
      var activeFilter = 'all';
      var buttons = document.querySelectorAll('.filter-btn');
      var search = document.getElementById('ep-search');
      var rows = document.querySelectorAll('.ep-row');
      function applyFilters() {{
        var q = (search.value || '').trim().toLowerCase();
        rows.forEach(function (row) {{
          var statusOk = (activeFilter === 'all' || row.getAttribute('data-status') === activeFilter);
          var textOk = (!q || (row.getAttribute('data-search') || '').indexOf(q) !== -1);
          row.style.display = (statusOk && textOk) ? '' : 'none';
        }});
      }}
      buttons.forEach(function (btn) {{
        btn.addEventListener('click', function () {{
          buttons.forEach(function (b) {{ b.classList.remove('active'); }});
          btn.classList.add('active');
          activeFilter = btn.getAttribute('data-filter');
          applyFilters();
        }});
      }});
      search.addEventListener('input', applyFilters);
      document.getElementById('export-json-btn').addEventListener('click', function () {{
        var data = document.getElementById('metrics-payload').textContent;
        var blob = new Blob([data], {{ type: 'application/json' }});
        var url = URL.createObjectURL(blob);
        var a = document.createElement('a');
        a.href = url;
        a.download = 'r8-integration-metrics.json';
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
    return len(results)


def main():
    count = generate_dashboard()
    print(f"[PASS] Generated docs/r8-integration-dashboard.html ({count} endpoint rows).")
    sys.exit(0)


if __name__ == "__main__":
    main()
