"""Generate a standalone offline Bilingual Curriculum Glossary (HTML)."""

import html
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
LESSONS_PATH = ROOT_DIR / "sample_data" / "lessons.json"
GLOSSARY_HTML_PATH = ROOT_DIR / "docs" / "bilingual-glossary.html"


def generate_glossary():
    """Extract all keyConcepts from sample_data/lessons.json into docs/bilingual-glossary.html."""
    lessons_doc = json.loads(LESSONS_PATH.read_text(encoding="utf-8"))
    lessons = lessons_doc["lessons"]

    entries = []
    topics = set()
    for lesson in lessons:
        lang = lesson["languageCode"]
        topic = lesson["subject"]
        topics.add(topic)
        for c in lesson.get("keyConcepts", []):
            entries.append(
                {
                    "term": c["term"],
                    "definition": c["definition"],
                    "lang": lang,
                    "langLabel": lesson["language"],
                    "subject": topic,
                    "lessonId": lesson["lessonId"],
                    "lessonTopic": lesson["topic"],
                }
            )

    sorted_topics = sorted(topics)
    topic_opts = "".join(
        f"<option value='{html.escape(t, quote=True)}'>{html.escape(t)}</option>"
        for t in sorted_topics
    )

    cards_html = []
    for e in entries:
        lang = html.escape(e["lang"], quote=True)
        subj = html.escape(e["subject"], quote=True)
        search_blob = html.escape(
            f"{e['term']} {e['definition']} {e['subject']} {e['lessonTopic']} {e['lessonId']}".casefold(),
            quote=True,
        )
        cards_html.append(
            f"<article class='term-card' data-lang='{lang}' data-topic='{subj}' data-search='{search_blob}' lang='{lang}'>"
            f"<div class='badges'>"
            f"<span class='badge badge-{lang}'>{html.escape(e['langLabel'])}</span>"
            f"<span class='badge'>{html.escape(e['subject'])}</span>"
            f"<span class='lid'><code>{html.escape(e['lessonId'])}</code></span>"
            f"</div>"
            f"<h3>{html.escape(e['term'])}</h3>"
            f"<p>{html.escape(e['definition'])}</p>"
            f"</article>"
        )

    generated_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>VidyaSetu – Offline Bilingual Curriculum Glossary</title>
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
    .container {{ max-width: 1080px; margin: 0 auto; }}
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
    .controls {{ display: flex; flex-wrap: wrap; gap: 0.6rem; margin-bottom: 1.25rem; align-items: center; }}
    .filter-btn, .topic-select {{
      background: var(--card);
      color: var(--text);
      border: 1px solid var(--border);
      padding: 0.48rem 0.8rem;
      border-radius: 0.5rem;
      font-size: 0.85rem;
      font-weight: 600;
    }}
    .filter-btn {{ cursor: pointer; }}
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
      gap: 0.9rem;
    }}
    .term-card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 0.75rem;
      padding: 1rem;
    }}
    .badges {{ display: flex; gap: 0.4rem; align-items: center; margin-bottom: 0.45rem; flex-wrap: wrap; }}
    .lid {{ margin-left: auto; color: var(--muted); font-size: 0.75rem; }}
    .badge {{ background: #334155; color: #e2e8f0; padding: 0.12rem 0.5rem; border-radius: 999px; font-size: 0.72rem; font-weight: 600; }}
    .badge-en {{ background: #14532d; color: #bbf7d0; }}
    .badge-te {{ background: #1e3a8a; color: #bfdbfe; }}
    .term-card h3 {{ margin: 0.2rem 0 0.4rem; font-size: 1.02rem; color: var(--accent); }}
    .term-card p {{ margin: 0; font-size: 0.88rem; color: #e2e8f0; }}
    code {{ font-family: ui-monospace, SFMono-Regular, Consolas, monospace; }}
    footer {{ color: var(--muted); font-size: 0.8rem; margin-top: 1.5rem; text-align: center; }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div>
        <h1>VidyaSetu – Bilingual Curriculum Glossary</h1>
        <div class="subtitle">{len(entries)} Key Terms &bull; {len(sorted_topics)} Subjects &bull; Generated (UTC): {html.escape(generated_utc)}</div>
      </div>
      <a class="nav-link" href="qa-portal.html">&larr; QA Portal</a>
    </header>

    <div class="banner">
      <strong>Illustrative Hackathon QA &amp; Study Material:</strong>
      Extracted offline from <code>sample_data/lessons.json</code>. Zero external URLs or CDN dependencies.
    </div>

    <div class="controls">
      <button type="button" class="filter-btn active" onclick="setLang('all', this)">All ({len(entries)})</button>
      <button type="button" class="filter-btn" onclick="setLang('en', this)">English</button>
      <button type="button" class="filter-btn" onclick="setLang('te', this)">Telugu (తెలుగు)</button>
      <select id="topicFilter" class="topic-select" aria-label="Filter glossary by subject" onchange="applyFilters()">
        <option value="all">All Subjects</option>
        {topic_opts}
      </select>
      <input id="searchBox" class="search-input" type="search" aria-label="Search glossary terms" placeholder="Search term or definition (EN / TE)..." oninput="applyFilters()">
    </div>

    <main class="grid">
      {''.join(cards_html)}
    </main>

    <footer>Team HEXO ELITE | Bilingual Glossary QA by Sai Harshini Eemani</footer>
  </div>

  <script>
    var curLang = 'all';
    function setLang(val, btn) {{
      curLang = val;
      var btns = document.querySelectorAll('.filter-btn');
      for (var i = 0; i < btns.length; i++) btns[i].classList.remove('active');
      btn.classList.add('active');
      applyFilters();
    }}
    function applyFilters() {{
      var topic = document.getElementById('topicFilter').value;
      var q = document.getElementById('searchBox').value.trim().toLowerCase();
      var cards = document.querySelectorAll('.term-card');
      for (var i = 0; i < cards.length; i++) {{
        var c = cards[i];
        var okLang = (curLang === 'all') || (c.getAttribute('data-lang') === curLang);
        var okTopic = (topic === 'all') || (c.getAttribute('data-topic') === topic);
        var okQ = (!q) || (c.getAttribute('data-search').indexOf(q) !== -1);
        c.style.display = (okLang && okTopic && okQ) ? '' : 'none';
      }}
    }}
  </script>
</body>
</html>
"""
    GLOSSARY_HTML_PATH.write_text(html_doc, encoding="utf-8")
    return len(entries)


def main():
    count = generate_glossary()
    print(f"[PASS] Bilingual glossary generated: {GLOSSARY_HTML_PATH.relative_to(ROOT_DIR)} ({count} terms, 0 external URLs).")
    sys.exit(0)


if __name__ == "__main__":
    main()
