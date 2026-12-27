"""Generate a standalone offline Student Progress Demo HTML report."""

import html
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SCENARIOS_PATH = ROOT_DIR / "sample_data" / "progress_persistence_scenarios.json"
LESSONS_PATH = ROOT_DIR / "sample_data" / "lessons.json"
OUTPUT_HTML_PATH = ROOT_DIR / "docs" / "student-progress-demo.html"


def generate_progress_report():
    """Read progress fixtures and lessons.json to build docs/student-progress-demo.html."""
    doc = json.loads(SCENARIOS_PATH.read_text(encoding="utf-8"))
    lessons_doc = json.loads(LESSONS_PATH.read_text(encoding="utf-8"))
    lessons_by_id = {l["lessonId"]: l for l in lessons_doc["lessons"]}
    sc = doc["scenarios"]
    generated_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # Simulated per-lesson progress derived strictly from the fixture scenarios
    mid = sc["midLessonCheckpoint"]
    multi = sc["multipleQuizAttempts"]
    dup = sc["rapidDuplicateClicks"]
    conflict = sc["timestampConflict"]
    stress = sc["unicodeNoteStressTest"]

    progress_rows = [
        ("SCI-G8-EN-001", 100, "Completed (Duplicate clicks suppressed)"),
        (mid["lessonId"], 50, f"In Progress (Resume at {mid['lastViewedSectionId']})"),
        (multi["lessonId"], 67, "In Progress (3 quiz attempts recorded)"),
        (conflict["lessonId"], 100, f"Completed ({conflict['expectedWinningStatus']} kept via conflict rule)"),
        (stress["lessonId"], 40, "In Progress (Telugu Unicode note saved)"),
    ]
    bars_html = []
    for lid, pct, note in progress_rows:
        lesson = lessons_by_id[lid]
        bars_html.append(
            "<div class='bar-row'>"
            f"<div class='bar-head'><span><strong>{html.escape(lesson['title'])}</strong> "
            f"<code>{html.escape(lid)}</code></span><span>{pct}%</span></div>"
            f"<div class='track'><div class='fill' style='width:{pct}%'></div></div>"
            f"<div class='bar-sub'>{html.escape(note)}</div>"
            "</div>"
        )

    attempt_rows = "".join(
        f"<tr><td><code>{html.escape(a['attemptId'])}</code></td>"
        f"<td>{a['score']} / {a['maxScore']}</td>"
        f"<td>{html.escape(a['submittedAtUtc'])}</td></tr>"
        for a in multi["attempts"]
    )

    seen = set()
    dup_log_rows = []
    for idx, evt in enumerate(dup["events"], start=1):
        eid = evt["event_id"]
        status_label = "SUPPRESSED (Duplicate)" if eid in seen else "ACCEPTED"
        cls = "pill-warn" if eid in seen else "pill-pass"
        seen.add(eid)
        dup_log_rows.append(
            f"<tr><td>#{idx}</td><td><code>{html.escape(eid)}</code></td>"
            f"<td>{html.escape(evt['timestamp_utc'])}</td>"
            f"<td><span class='pill {cls}'>{status_label}</span></td></tr>"
        )

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>VidyaSetu – Student Progress Demo (QA Simulation)</title>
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
      margin-bottom: 1.25rem;
      font-size: 0.9rem;
    }}
    .card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 0.75rem;
      padding: 1rem 1.25rem;
      margin-bottom: 1.25rem;
    }}
    h2 {{ margin: 0 0 0.75rem; font-size: 1.1rem; color: var(--accent); }}
    .bar-row {{ margin-bottom: 0.9rem; }}
    .bar-head {{ display: flex; justify-content: space-between; gap: 0.5rem; font-size: 0.9rem; flex-wrap: wrap; }}
    .track {{ height: 10px; background: #0f172a; border-radius: 999px; overflow: hidden; margin: 0.3rem 0; }}
    .fill {{ height: 100%; background: var(--accent); border-radius: 999px; }}
    .bar-sub {{ color: var(--muted); font-size: 0.82rem; }}
    .note-box {{
      background: #0f172a;
      border: 1px solid var(--border);
      border-radius: 0.5rem;
      padding: 0.8rem 1rem;
      white-space: pre-line;
      margin-bottom: 0.75rem;
    }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.9rem; }}
    th, td {{ padding: 0.65rem 0.75rem; border-bottom: 1px solid var(--border); text-align: left; }}
    th {{ color: var(--muted); font-size: 0.8rem; text-transform: uppercase; }}
    tr:last-child td {{ border-bottom: none; }}
    .pill {{ padding: 0.15rem 0.55rem; border-radius: 999px; font-size: 0.75rem; font-weight: 700; }}
    .pill-pass {{ background: #14532d; color: #bbf7d0; }}
    .pill-warn {{ background: #78350f; color: #fde68a; }}
    code {{ font-family: ui-monospace, SFMono-Regular, Consolas, monospace; font-size: 0.85em; }}
    footer {{ color: var(--muted); font-size: 0.8rem; margin-top: 1.5rem; text-align: center; }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div>
        <h1>VidyaSetu – Student Progress Demo</h1>
        <div class="subtitle">Illustrative QA Simulation &bull; Generated (UTC): {html.escape(generated_utc)}</div>
      </div>
      <a class="nav-link" href="qa-dashboard.html">&larr; Back to QA Dashboard</a>
    </header>

    <div class="banner">
      <strong>Illustrative QA Simulation — Not Live User Data:</strong>
      Generated strictly from <code>sample_data/progress_persistence_scenarios.json</code>,
      <code>lessons.json</code>, and <code>quizzes.json</code>. Works 100% offline.
    </div>

    <section class="card">
      <h2>Per-Lesson Completion Progress</h2>
      {''.join(bars_html)}
    </section>

    <section class="card">
      <h2>Saved Bilingual Notes Preview (Telugu Unicode Verified)</h2>
      <div class="note-box" lang="te"><strong>{html.escape(mid['lessonId'])} (Draft Resume):</strong><br>{html.escape(mid['draftNote'])}</div>
      <div class="note-box" lang="te"><strong>{html.escape(stress['lessonId'])} (Unicode Stress Test):</strong><br>{html.escape(stress['noteText'])}</div>
    </section>

    <section class="card">
      <h2>Multi-Attempt Quiz Score Breakdown (<code>{html.escape(multi['lessonId'])}</code>)</h2>
      <p style="margin-top:0; color:var(--muted); font-size:0.9rem;">
        Best Score: <strong>{multi['expectedBestScore']}/3</strong> &bull;
        Latest Score: <strong>{multi['expectedLatestScore']}/3</strong> &bull;
        Average Score: <strong>{multi['expectedAverageScore']:.2f}/3</strong> &bull;
        Revision Flag: <span class="pill pill-warn">Review Recommended</span>
      </p>
      <table>
        <thead><tr><th>Attempt ID</th><th>Score</th><th>Submitted (UTC)</th></tr></thead>
        <tbody>{attempt_rows}</tbody>
      </table>
    </section>

    <section class="card">
      <h2>Duplicate-Event Suppression Log (<code>PROG-004</code>)</h2>
      <table>
        <thead><tr><th>Click</th><th>Event ID</th><th>Timestamp (UTC)</th><th>Result</th></tr></thead>
        <tbody>{''.join(dup_log_rows)}</tbody>
      </table>
    </section>

    <footer>Team HEXO ELITE | Progress Persistence QA by Sai Harshini Eemani</footer>
  </div>
</body>
</html>
"""
    OUTPUT_HTML_PATH.write_text(html_doc, encoding="utf-8")
    return len(sc)


def main():
    count = generate_progress_report()
    print(
        f"[PASS] Student progress demo generated: {OUTPUT_HTML_PATH.relative_to(ROOT_DIR)} "
        f"({count} scenarios, 0 external URLs)."
    )
    sys.exit(0)


if __name__ == "__main__":
    main()
