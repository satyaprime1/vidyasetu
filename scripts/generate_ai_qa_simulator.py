"""Generate a standalone offline AI-Fallback QA Simulator HTML page."""

import html
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
BANK_PATH = ROOT_DIR / "sample_data" / "ai_fallback_eval_bank.json"
SIMULATOR_HTML_PATH = ROOT_DIR / "docs" / "ai-fallback-qa-simulator.html"


def generate_ai_simulator():
    """Render docs/ai-fallback-qa-simulator.html from sample_data/ai_fallback_eval_bank.json."""
    doc = json.loads(BANK_PATH.read_text(encoding="utf-8"))
    scenarios = doc["scenarios"]
    generated_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    cards_html = []
    for s in scenarios:
        lang = html.escape(s["language"], quote=True)
        cat = html.escape(s["category"], quote=True)
        kw_html = ", ".join(html.escape(k) for k in s["grounding_keywords"]) or "None (edge/safety)"
        prompt_display = s["student_prompt"] if s["student_prompt"].strip() else "(empty/whitespace prompt)"
        search_blob = html.escape(
            f"{s['eval_id']} {s['lesson_id']} {prompt_display} {s['offline_fallback_response']}".casefold(),
            quote=True,
        )
        cards_html.append(
            f"<details class='eval-card' data-lang='{lang}' data-cat='{cat}' data-search='{search_blob}' lang='{lang}'>"
            f"<summary>"
            f"<div class='badges'>"
            f"<span class='badge badge-{lang}'>{lang.upper()}</span>"
            f"<span class='badge'>{html.escape(s['category'])}</span>"
            f"<span class='badge'><code>{html.escape(s['lesson_id'])}</code></span>"
            f"<span class='eval-id'><code>{html.escape(s['eval_id'])}</code></span>"
            f"</div>"
            f"<div class='prompt-title'>{html.escape(prompt_display)}</div>"
            f"</summary>"
            f"<div class='card-body'>"
            f"<p><strong>Expected Offline Fallback (<code>{html.escape(s['response_mode'])}</code>):</strong><br>"
            f"{html.escape(s['offline_fallback_response'])}</p>"
            f"<p><strong>Expected Behavior:</strong> {html.escape(s['expected_behavior'])}</p>"
            f"<p><strong>Grounding Keywords:</strong> {kw_html}</p>"
            f"<p><strong>QA Pass Criteria:</strong> {html.escape(s['pass_criteria'])}</p>"
            f"</div>"
            f"</details>"
        )

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>VidyaSetu – Offline AI-Fallback QA Simulator</title>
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
      line-height: 1.6;
    }}
    .container {{ max-width: 1040px; margin: 0 auto; }}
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
    .nav-link {{
      color: var(--accent);
      text-decoration: none;
      border: 1px solid var(--border);
      padding: 0.45rem 0.85rem;
      border-radius: 0.5rem;
      font-size: 0.85rem;
      background: var(--card);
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
    .controls {{ display: flex; flex-wrap: wrap; gap: 0.55rem; margin-bottom: 1.1rem; align-items: center; }}
    .filter-btn {{
      background: var(--card);
      color: var(--text);
      border: 1px solid var(--border);
      padding: 0.45rem 0.75rem;
      border-radius: 0.5rem;
      cursor: pointer;
      font-weight: 600;
      font-size: 0.82rem;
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
    .eval-card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 0.75rem;
      margin-bottom: 0.85rem;
      overflow: hidden;
    }}
    summary {{ padding: 0.9rem 1.1rem; cursor: pointer; list-style: none; }}
    .badges {{ display: flex; flex-wrap: wrap; gap: 0.4rem; align-items: center; margin-bottom: 0.4rem; }}
    .eval-id {{ margin-left: auto; color: var(--muted); font-size: 0.78rem; }}
    .badge {{ background: #334155; color: #e2e8f0; padding: 0.12rem 0.5rem; border-radius: 999px; font-size: 0.72rem; font-weight: 600; }}
    .badge-en {{ background: #14532d; color: #bbf7d0; }}
    .badge-te {{ background: #1e3a8a; color: #bfdbfe; }}
    .prompt-title {{ font-weight: 700; font-size: 1rem; }}
    .card-body {{ padding: 0.2rem 1.1rem 1rem; border-top: 1px solid var(--border); font-size: 0.9rem; color: #e2e8f0; }}
    code {{ font-family: ui-monospace, SFMono-Regular, Consolas, monospace; font-size: 0.85em; }}
    footer {{ color: var(--muted); font-size: 0.8rem; margin-top: 1.5rem; text-align: center; }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div>
        <h1>VidyaSetu – Offline AI-Fallback QA Simulator</h1>
        <div class="subtitle">{len(scenarios)} QA Evaluation Scenarios &bull; Generated (UTC): {html.escape(generated_utc)}</div>
      </div>
      <a class="nav-link" href="qa-dashboard.html">&larr; QA Dashboard</a>
    </header>

    <div class="banner">
      <strong>Offline QA Evaluation Simulator — Not Live AI:</strong>
      Inspect expected grounded answers, offline fallbacks, and safety criteria from
      <code>sample_data/ai_fallback_eval_bank.json</code>. Zero external APIs or CDN dependencies.
    </div>

    <div class="controls">
      <button type="button" class="filter-btn lang-btn active" onclick="setLang('all', this)">All Langs</button>
      <button type="button" class="filter-btn lang-btn" onclick="setLang('en', this)">English</button>
      <button type="button" class="filter-btn lang-btn" onclick="setLang('te', this)">Telugu</button>
      <button type="button" class="filter-btn cat-btn active" onclick="setCat('all', this)">All Categories</button>
      <button type="button" class="filter-btn cat-btn" onclick="setCat('grounded_qa', this)">Grounded Q&amp;A</button>
      <button type="button" class="filter-btn cat-btn" onclick="setCat('offline_fallback', this)">Offline Fallback</button>
      <button type="button" class="filter-btn cat-btn" onclick="setCat('safety_edge', this)">Safety &amp; Edge</button>
      <input id="searchBox" class="search-input" type="search" placeholder="Search prompt, eval ID, or lesson..." oninput="applyFilters()">
    </div>

    <main>
      {''.join(cards_html)}
    </main>

    <footer>Team HEXO ELITE | AI Fallback QA by Sai Harshini Eemani</footer>
  </div>

  <script>
    var curLang = 'all';
    var curCat = 'all';
    function setLang(val, btn) {{
      curLang = val;
      var btns = document.querySelectorAll('.lang-btn');
      for (var i = 0; i < btns.length; i++) btns[i].classList.remove('active');
      btn.classList.add('active');
      applyFilters();
    }}
    function setCat(val, btn) {{
      curCat = val;
      var btns = document.querySelectorAll('.cat-btn');
      for (var i = 0; i < btns.length; i++) btns[i].classList.remove('active');
      btn.classList.add('active');
      applyFilters();
    }}
    function applyFilters() {{
      var q = document.getElementById('searchBox').value.trim().toLowerCase();
      var cards = document.querySelectorAll('.eval-card');
      for (var i = 0; i < cards.length; i++) {{
        var c = cards[i];
        var okLang = (curLang === 'all') || (c.getAttribute('data-lang') === curLang);
        var okCat = (curCat === 'all') || (c.getAttribute('data-cat') === curCat);
        var okQ = (!q) || (c.getAttribute('data-search').indexOf(q) !== -1);
        c.style.display = (okLang && okCat && okQ) ? '' : 'none';
      }}
    }}
  </script>
</body>
</html>
"""
    SIMULATOR_HTML_PATH.write_text(html_doc, encoding="utf-8")
    return len(scenarios)


def main():
    count = generate_ai_simulator()
    print(f"[PASS] AI fallback QA simulator generated: {SIMULATOR_HTML_PATH.relative_to(ROOT_DIR)} ({count} scenarios, 0 external URLs).")
    sys.exit(0)


if __name__ == "__main__":
    main()
