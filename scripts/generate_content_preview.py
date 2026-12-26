"""Generate a standalone offline Interactive Content & Quiz QA Previewer (HTML)."""

import html
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
LESSONS_PATH = ROOT_DIR / "sample_data" / "lessons.json"
QUIZZES_PATH = ROOT_DIR / "sample_data" / "quizzes.json"
PREVIEW_HTML_PATH = ROOT_DIR / "docs" / "content-preview.html"


def render_quiz_block(questions, label):
    """Render interactive MCQ cards with HTML-escaped data attributes for offline JS checking."""
    if not questions:
        return ""
    items = []
    for idx, q in enumerate(questions, start=1):
        diff = q.get("difficulty", "practice")
        correct_idx = q["correctAnswerIndex"]
        correct_ans = html.escape(q["correctAnswer"], quote=True)
        explanation = html.escape(q["explanation"], quote=True)
        opts_html = []
        for o_idx, opt in enumerate(q["options"]):
            is_right = "true" if o_idx == correct_idx else "false"
            opts_html.append(
                f"<button type='button' class='opt-btn' data-correct='{is_right}' "
                f"data-answer='{correct_ans}' data-explanation='{explanation}' "
                f"onclick='checkOption(this)'>{html.escape(opt)}</button>"
            )
        items.append(
            "<div class='quiz-item'>"
            f"<div class='quiz-q'><strong>Q{idx}</strong> "
            f"<span class='tag'>{html.escape(diff)}</span> "
            f"{html.escape(q['question'])}</div>"
            f"<div class='opt-grid'>{''.join(opts_html)}</div>"
            "<div class='quiz-feedback' aria-live='polite'></div>"
            "</div>"
        )
    return f"<div class='quiz-section'><h4>{html.escape(label)} ({len(questions)})</h4>{''.join(items)}</div>"


def render_lesson_card(lesson, bank_questions):
    """Render a single expandable lesson card with objectives, sections, concepts, and quizzes."""
    lid = lesson["lessonId"]
    lang = lesson["languageCode"]
    lang_label = lesson["language"]
    search_blob = html.escape(f"{lesson['title']} {lesson['topic']} {lesson['subject']} {lid}".casefold(), quote=True)

    objectives_html = "".join(f"<li>{html.escape(obj)}</li>" for obj in lesson["learningObjectives"])
    sections_html = []
    for sec in lesson["contentSections"]:
        kps = "".join(f"<li>{html.escape(kp)}</li>" for kp in sec["keyPoints"])
        sections_html.append(
            "<div class='sec-box'>"
            f"<h4>{html.escape(sec['heading'])}</h4>"
            f"<p>{html.escape(sec['body']).replace(chr(10), '<br>')}</p>"
            f"<ul>{kps}</ul>"
            "</div>"
        )

    concepts_html = "".join(
        f"<li><strong>{html.escape(c['term'])}:</strong> {html.escape(c['definition'])}</li>"
        for c in lesson["keyConcepts"]
    )
    examples_html = "".join(f"<li>{html.escape(ex)}</li>" for ex in lesson.get("realLifeExamples", []))

    embedded_quiz_html = render_quiz_block(lesson.get("practiceQuestions", []), "Embedded Lesson Practice Quiz")
    bank_quiz_html = render_quiz_block(bank_questions, "Quiz Bank Questions (quizzes.json)")

    return f"""
    <details class="lesson-card" data-lang="{html.escape(lang, quote=True)}" data-search="{search_blob}" lang="{html.escape(lang, quote=True)}">
      <summary class="lesson-summary">
        <div class="summary-top">
          <span class="badge badge-{html.escape(lang, quote=True)}">{html.escape(lang_label)} ({html.escape(lang)})</span>
          <span class="badge">{html.escape(lesson['subject'])}</span>
          <span class="badge">Grade {lesson['grade']}</span>
          <span class="badge">{lesson['estimatedMinutes']} min</span>
        </div>
        <div class="lesson-title">{html.escape(lesson['title'])}</div>
        <div class="lesson-meta">
          <code>{html.escape(lid)}</code> &bull; Topic: {html.escape(lesson['topic'])} &bull;
          v{html.escape(lesson.get('version', '1.0.0'))} &bull;
          Priority: {html.escape(lesson.get('offline_cache_priority', 'high'))} &bull;
          {lesson.get('estimated_size_bytes', 0):,} bytes
        </div>
      </summary>
      <div class="lesson-body">
        <p class="notice-inline">{html.escape(lesson['contentNotice'])}</p>
        <p>{html.escape(lesson['shortDescription'])}</p>
        <h4>Learning Objectives</h4>
        <ul>{objectives_html}</ul>
        {''.join(sections_html)}
        <h4>Key Concepts</h4>
        <ul>{concepts_html}</ul>
        <h4>Real-Life Examples</h4>
        <ul>{examples_html}</ul>
        <h4>Summary</h4>
        <p>{html.escape(lesson['summary'])}</p>
        {embedded_quiz_html}
        {bank_quiz_html}
      </div>
    </details>
    """


def generate_preview():
    """Read lessons.json and quizzes.json and write docs/content-preview.html."""
    lessons_doc = json.loads(LESSONS_PATH.read_text(encoding="utf-8"))
    quizzes_doc = json.loads(QUIZZES_PATH.read_text(encoding="utf-8"))
    lessons = lessons_doc["lessons"]
    questions = quizzes_doc["questions"]

    questions_by_lesson = {}
    for q in questions:
        questions_by_lesson.setdefault(q["lessonId"], []).append(q)

    cards_html = "".join(
        render_lesson_card(lesson, questions_by_lesson.get(lesson["lessonId"], []))
        for lesson in lessons
    )
    generated_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>VidyaSetu – Offline Content &amp; Quiz QA Previewer</title>
  <style>
    :root {{
      --bg: #0f172a;
      --card: #1e293b;
      --card-inner: #0f172a;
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
    .container {{ max-width: 1024px; margin: 0 auto; }}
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
    .controls {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.75rem;
      margin-bottom: 1.25rem;
      align-items: center;
    }}
    .filter-btn {{
      background: var(--card);
      color: var(--text);
      border: 1px solid var(--border);
      padding: 0.5rem 0.9rem;
      border-radius: 0.5rem;
      cursor: pointer;
      font-weight: 600;
    }}
    .filter-btn.active {{ background: var(--accent); color: #0f172a; border-color: var(--accent); }}
    .search-input {{
      flex: 1 1 240px;
      background: var(--card);
      color: var(--text);
      border: 1px solid var(--border);
      padding: 0.55rem 0.85rem;
      border-radius: 0.5rem;
      font-size: 0.95rem;
    }}
    .lesson-card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 0.75rem;
      margin-bottom: 1rem;
      overflow: hidden;
    }}
    .lesson-summary {{
      padding: 1rem 1.25rem;
      cursor: pointer;
      list-style: none;
    }}
    .summary-top {{ display: flex; flex-wrap: wrap; gap: 0.4rem; margin-bottom: 0.45rem; }}
    .badge {{
      background: #334155;
      color: #e2e8f0;
      padding: 0.15rem 0.55rem;
      border-radius: 999px;
      font-size: 0.75rem;
      font-weight: 600;
    }}
    .badge-te {{ background: #1e3a8a; color: #bfdbfe; }}
    .badge-en {{ background: #14532d; color: #bbf7d0; }}
    .lesson-title {{ font-size: 1.1rem; font-weight: 700; }}
    .lesson-meta {{ color: var(--muted); font-size: 0.82rem; margin-top: 0.25rem; }}
    .lesson-body {{
      padding: 0 1.25rem 1.25rem;
      border-top: 1px solid var(--border);
    }}
    .notice-inline {{ color: #fde68a; font-size: 0.85rem; margin-top: 0.85rem; }}
    .sec-box {{
      background: var(--card-inner);
      border: 1px solid var(--border);
      border-radius: 0.5rem;
      padding: 0.85rem 1rem;
      margin: 0.75rem 0;
    }}
    .sec-box h4, .quiz-section h4 {{ margin: 0 0 0.4rem; color: var(--accent); }}
    .quiz-section {{ margin-top: 1.1rem; }}
    .quiz-item {{
      background: var(--card-inner);
      border: 1px solid var(--border);
      border-radius: 0.5rem;
      padding: 0.85rem 1rem;
      margin-bottom: 0.75rem;
    }}
    .tag {{
      background: #334155;
      color: #cbd5e1;
      padding: 0.1rem 0.45rem;
      border-radius: 0.35rem;
      font-size: 0.72rem;
      text-transform: uppercase;
    }}
    .opt-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
      gap: 0.5rem;
      margin-top: 0.6rem;
    }}
    .opt-btn {{
      text-align: left;
      background: var(--card);
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 0.45rem;
      padding: 0.55rem 0.75rem;
      cursor: pointer;
      font-size: 0.9rem;
    }}
    .opt-btn.is-right {{ background: #14532d; border-color: #22c55e; color: #dcfce7; }}
    .opt-btn.is-wrong {{ background: #7f1d1d; border-color: #ef4444; color: #fee2e2; }}
    .quiz-feedback {{ margin-top: 0.55rem; font-size: 0.88rem; color: #cbd5e1; }}
    code {{ font-family: ui-monospace, SFMono-Regular, Consolas, monospace; }}
    footer {{ color: var(--muted); font-size: 0.8rem; margin-top: 1.5rem; text-align: center; }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div>
        <h1>VidyaSetu – Interactive Content &amp; Quiz QA Previewer</h1>
        <div class="subtitle">{len(lessons)} Bilingual Lessons &bull; {len(questions)} Quiz Bank MCQs &bull; Generated (UTC): {html.escape(generated_utc)}</div>
      </div>
      <a class="nav-link" href="qa-dashboard.html">&larr; Back to QA Dashboard</a>
    </header>

    <div class="banner">
      <strong>Illustrative QA Preview Tool:</strong> This offline HTML page is a QA verification aid for inspecting
      <code>sample_data/lessons.json</code> and <code>sample_data/quizzes.json</code>—not the production React app.
      Content is illustrative hackathon sample data, not official textbook material.
    </div>

    <div class="controls">
      <button type="button" class="filter-btn active" onclick="setLang('all', this)">All ({len(lessons)})</button>
      <button type="button" class="filter-btn" onclick="setLang('en', this)">English</button>
      <button type="button" class="filter-btn" onclick="setLang('te', this)">Telugu (తెలుగు)</button>
      <input id="searchBox" class="search-input" type="search" placeholder="Search lesson title, topic, or ID (EN / TE)..." oninput="applyFilters()">
    </div>

    <main id="lessonList">
      {cards_html}
    </main>

    <footer>Team HEXO ELITE | QA &amp; Educational Content Verification by Sai Harshini Eemani</footer>
  </div>

  <script>
    var activeLang = 'all';
    function setLang(lang, btn) {{
      activeLang = lang;
      var btns = document.querySelectorAll('.filter-btn');
      for (var i = 0; i < btns.length; i++) btns[i].classList.remove('active');
      btn.classList.add('active');
      applyFilters();
    }}
    function applyFilters() {{
      var q = document.getElementById('searchBox').value.trim().toLowerCase();
      var cards = document.querySelectorAll('.lesson-card');
      for (var i = 0; i < cards.length; i++) {{
        var card = cards[i];
        var langMatch = (activeLang === 'all') || (card.getAttribute('data-lang') === activeLang);
        var textMatch = (!q) || (card.getAttribute('data-search').indexOf(q) !== -1);
        card.style.display = (langMatch && textMatch) ? '' : 'none';
      }}
    }}
    function checkOption(btn) {{
      var item = btn.closest('.quiz-item');
      var allBtns = item.querySelectorAll('.opt-btn');
      for (var i = 0; i < allBtns.length; i++) {{
        allBtns[i].classList.remove('is-right', 'is-wrong');
      }}
      var isCorrect = btn.getAttribute('data-correct') === 'true';
      btn.classList.add(isCorrect ? 'is-right' : 'is-wrong');
      var fb = item.querySelector('.quiz-feedback');
      var prefix = isCorrect ? '✓ Correct! ' : '✕ Incorrect. Correct answer: ' + btn.getAttribute('data-answer') + '. ';
      fb.textContent = prefix + btn.getAttribute('data-explanation');
    }}
  </script>
</body>
</html>
"""
    PREVIEW_HTML_PATH.write_text(html_doc, encoding="utf-8")
    return len(lessons), len(questions)


def main():
    lesson_count, quiz_count = generate_preview()
    print(
        f"[PASS] Content preview generated: {PREVIEW_HTML_PATH.relative_to(ROOT_DIR)} "
        f"({lesson_count} lessons, {quiz_count} quiz bank MCQs, 0 external dependencies)."
    )
    sys.exit(0)


if __name__ == "__main__":
    main()
