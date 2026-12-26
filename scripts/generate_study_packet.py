"""Generate an offline Bilingual Flashcard & Printable Study Packet (HTML)."""

import html
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
LESSONS_PATH = ROOT_DIR / "sample_data" / "lessons.json"
QUIZZES_PATH = ROOT_DIR / "sample_data" / "quizzes.json"
STUDY_PACKET_PATH = ROOT_DIR / "docs" / "study-packet.html"


def build_flashcards(lessons, questions):
    """Build flashcard dicts from lesson keyConcepts and quiz bank Q&As."""
    cards = []
    for lesson in lessons:
        lang = lesson["languageCode"]
        topic = lesson["topic"]
        lid = lesson["lessonId"]
        for concept in lesson.get("keyConcepts", []):
            cards.append(
                {
                    "kind": "Concept",
                    "lang": lang,
                    "topic": topic,
                    "lessonId": lid,
                    "front": concept["term"],
                    "back": concept["definition"],
                }
            )
    for q in questions:
        cards.append(
            {
                "kind": f"Quiz ({q.get('difficulty', 'practice')})",
                "lang": q["languageCode"],
                "topic": q["topic"],
                "lessonId": q["lessonId"],
                "front": q["question"],
                "back": f"Answer: {q['correctAnswer']} — {q['explanation']}",
            }
        )
    return cards


def render_flashcard_html(card, idx):
    """Render a single interactive flip-card."""
    lang = html.escape(card["lang"], quote=True)
    return (
        f"<button type='button' class='flip-card' data-lang='{lang}' lang='{lang}' "
        f"onclick='this.classList.toggle(\"flipped\")' aria-pressed='false'>"
        f"<div class='card-top'>"
        f"<span class='badge badge-{lang}'>{html.escape(card['lang'].upper())}</span>"
        f"<span class='badge'>{html.escape(card['kind'])}</span>"
        f"<span class='card-num'>#{idx}</span>"
        f"</div>"
        f"<div class='card-front'><strong>Front:</strong> {html.escape(card['front'])}</div>"
        f"<div class='card-back'><strong>Back:</strong> {html.escape(card['back'])}</div>"
        f"<div class='card-hint'>Tap / Click to flip</div>"
        f"</button>"
    )


def render_print_sheet(lesson):
    """Render a printable Class 8 summary + key-concept sheet per lesson."""
    lang = html.escape(lesson["languageCode"], quote=True)
    concepts_li = "".join(
        f"<li><strong>{html.escape(c['term'])}:</strong> {html.escape(c['definition'])}</li>"
        for c in lesson.get("keyConcepts", [])
    )
    return (
        f"<article class='sheet-card' data-lang='{lang}' lang='{lang}'>"
        f"<h3>{html.escape(lesson['title'])} "
        f"<span class='sheet-meta'>({html.escape(lesson['language'])} &bull; {html.escape(lesson['lessonId'])})</span></h3>"
        f"<p><strong>Summary:</strong> {html.escape(lesson['summary'])}</p>"
        f"<ul>{concepts_li}</ul>"
        f"</article>"
    )


def generate_study_packet():
    """Read lessons.json and quizzes.json and write docs/study-packet.html."""
    lessons_doc = json.loads(LESSONS_PATH.read_text(encoding="utf-8"))
    quizzes_doc = json.loads(QUIZZES_PATH.read_text(encoding="utf-8"))
    lessons = lessons_doc["lessons"]
    questions = quizzes_doc["questions"]

    cards = build_flashcards(lessons, questions)
    cards_html = "".join(render_flashcard_html(c, i) for i, c in enumerate(cards, start=1))
    sheets_html = "".join(render_print_sheet(l) for l in lessons)
    generated_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>VidyaSetu – Offline Flashcards &amp; Printable Study Packet</title>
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
    .nav-actions {{ display: flex; gap: 0.5rem; flex-wrap: wrap; }}
    .btn-link, .filter-btn {{
      background: var(--card);
      color: var(--text);
      border: 1px solid var(--border);
      padding: 0.45rem 0.85rem;
      border-radius: 0.5rem;
      font-size: 0.85rem;
      cursor: pointer;
      text-decoration: none;
      font-weight: 600;
    }}
    .filter-btn.active {{ background: var(--accent); color: #0f172a; border-color: var(--accent); }}
    .banner {{
      background: #172554;
      border: 1px solid #1d4ed8;
      color: #dbeafe;
      padding: 0.75rem 1rem;
      border-radius: 0.6rem;
      margin-bottom: 1rem;
      font-size: 0.9rem;
    }}
    .controls {{ display: flex; flex-wrap: wrap; gap: 0.6rem; margin-bottom: 1.25rem; }}
    .card-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
      gap: 0.9rem;
      margin-bottom: 2rem;
    }}
    .flip-card {{
      text-align: left;
      background: var(--card);
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 0.75rem;
      padding: 1rem;
      cursor: pointer;
      display: flex;
      flex-direction: column;
      gap: 0.55rem;
      min-height: 150px;
    }}
    .flip-card .card-back {{ display: none; color: #bbf7d0; }}
    .flip-card.flipped .card-front {{ display: none; }}
    .flip-card.flipped .card-back {{ display: block; }}
    .flip-card.flipped {{ border-color: #22c55e; background: #132a24; }}
    .card-top {{ display: flex; gap: 0.4rem; align-items: center; width: 100%; }}
    .card-num {{ margin-left: auto; color: var(--muted); font-size: 0.75rem; }}
    .card-hint {{ margin-top: auto; color: var(--muted); font-size: 0.75rem; }}
    .badge {{
      background: #334155;
      color: #e2e8f0;
      padding: 0.15rem 0.5rem;
      border-radius: 999px;
      font-size: 0.72rem;
      font-weight: 600;
    }}
    .badge-te {{ background: #1e3a8a; color: #bfdbfe; }}
    .badge-en {{ background: #14532d; color: #bbf7d0; }}
    .sheet-card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 0.75rem;
      padding: 1rem 1.25rem;
      margin-bottom: 1rem;
    }}
    .sheet-card h3 {{ margin: 0 0 0.5rem; color: var(--accent); }}
    .sheet-meta {{ color: var(--muted); font-size: 0.82rem; font-weight: 400; }}
    footer {{ color: var(--muted); font-size: 0.8rem; margin-top: 1.5rem; text-align: center; }}

    @media print {{
      body {{ background: #fff; color: #000; padding: 0; font-size: 11pt; }}
      .nav-actions, .controls, .card-hint, .flip-card {{ display: none !important; }}
      .banner {{ background: #f8fafc; color: #000; border: 1px solid #94a3b8; }}
      .sheet-card {{
        background: #fff;
        color: #000;
        border: 1px solid #cbd5e1;
        page-break-inside: avoid;
      }}
      .sheet-card h3, .sheet-meta {{ color: #000; }}
    }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div>
        <h1>VidyaSetu – Offline Flashcards &amp; Printable Study Packet</h1>
        <div class="subtitle">{len(cards)} Interactive Flashcards &bull; {len(lessons)} Printable Summary Sheets &bull; Generated (UTC): {html.escape(generated_utc)}</div>
      </div>
      <div class="nav-actions">
        <button type="button" class="btn-link" onclick="window.print()">Print / Save PDF</button>
        <a class="btn-link" href="qa-dashboard.html">&larr; QA Dashboard</a>
      </div>
    </header>

    <div class="banner">
      <strong>Illustrative Hackathon Revision Material:</strong> Created for offline student revision and QA verification.
      This is illustrative sample educational content, not official textbook material.
    </div>

    <div class="controls">
      <button type="button" class="filter-btn active" onclick="filterLang('all', this)">All ({len(cards)} Cards)</button>
      <button type="button" class="filter-btn" onclick="filterLang('en', this)">English</button>
      <button type="button" class="filter-btn" onclick="filterLang('te', this)">Telugu (తెలుగు)</button>
    </div>

    <section>
      <h2>Interactive Revision Flashcards (Tap to Flip)</h2>
      <div class="card-grid">
        {cards_html}
      </div>
    </section>

    <section>
      <h2>Printable Class 8 Summary &amp; Key-Concept Sheets</h2>
      {sheets_html}
    </section>

    <footer>Team HEXO ELITE | Bilingual Revision &amp; QA by Sai Harshini Eemani</footer>
  </div>

  <script>
    function filterLang(lang, btn) {{
      var btns = document.querySelectorAll('.filter-btn');
      for (var i = 0; i < btns.length; i++) btns[i].classList.remove('active');
      btn.classList.add('active');
      var items = document.querySelectorAll('[data-lang]');
      for (var j = 0; j < items.length; j++) {{
        var el = items[j];
        el.style.display = (lang === 'all' || el.getAttribute('data-lang') === lang) ? '' : 'none';
      }}
    }}
  </script>
</body>
</html>
"""
    STUDY_PACKET_PATH.write_text(html_doc, encoding="utf-8")
    return len(cards), len(lessons)


def main():
    card_count, sheet_count = generate_study_packet()
    print(
        f"[PASS] Study packet generated: {STUDY_PACKET_PATH.relative_to(ROOT_DIR)} "
        f"({card_count} flashcards, {sheet_count} printable sheets, 0 external URLs)."
    )
    sys.exit(0)


if __name__ == "__main__":
    main()
