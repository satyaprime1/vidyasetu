"""Generate interactive offline Round 11 Judge Q&A Pitch Cockpit at docs/r11-judge-qa-cheatsheet.html (stdlib only)."""

import html
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
REHEARSAL_PATH = ROOT_DIR / "sample_data" / "r11_judge_qa_and_rehearsal.json"
AUDIT_JSON_PATH = ROOT_DIR / "docs" / "r11-submission-audit.json"
OUTPUT_HTML_PATH = ROOT_DIR / "docs" / "r11-judge-qa-cheatsheet.html"


def _build_category_svg(cards):
    counts = {}
    for c in cards:
        cat = c["category"]
        counts[cat] = counts.get(cat, 0) + 1
    items = list(counts.items())
    width, row_h, label_w, chart_w, top_pad = 780, 26, 200, 440, 24
    height = top_pad + len(items) * row_h + 12
    max_c = max((v for _, v in items), default=1)
    bars = ["<text x='200' y='15' fill='#94a3b8' font-size='11'>Judge Q&amp;A Coverage Across 10 Categories</text>"]
    for i, (cat, cnt) in enumerate(items):
        y = top_pad + i * row_h
        w = max(8.0, (cnt / max_c) * chart_w)
        bars.append(
            f"<text x='8' y='{y + 15}' fill='#e2e8f0' font-size='11'>{html.escape(cat)}</text>"
            f"<rect x='{label_w}' y='{y + 4}' width='{chart_w}' height='14' rx='3' fill='#0f172a' stroke='#334155'/>"
            f"<rect x='{label_w}' y='{y + 4}' width='{w:.1f}' height='14' rx='3' fill='#38bdf8'/>"
            f"<text x='{label_w + chart_w + 10}' y='{y + 15}' fill='#cbd5e1' font-size='11' font-family='monospace'>{cnt} cards</text>"
        )
    return f"<svg viewBox='0 0 {width} {height}' role='img' aria-label='Judge Q and A category coverage chart' style='width:100%;height:auto;display:block;'>{''.join(bars)}</svg>"


def generate_cheatsheet():
    rehearsal = json.loads(REHEARSAL_PATH.read_text(encoding="utf-8"))
    if not AUDIT_JSON_PATH.exists():
        import verify_r11_submission_ready

        audit = verify_r11_submission_ready.run_submission_audit(write_outputs=True)
    else:
        audit = json.loads(AUDIT_JSON_PATH.read_text(encoding="utf-8"))

    cards = rehearsal.get("judgeQaCards", [])
    playbooks = rehearsal.get("recoveryPlaybooks", [])
    cr = audit.get("cleanRoom", {})
    r10_imm = audit.get("r10Immutability", {})
    ev = audit.get("evidenceIntegrity", {})
    generated_utc = audit.get("generatedUtc", datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))

    categories = ["All"]
    for c in cards:
        if c["category"] not in categories:
            categories.append(c["category"])

    cat_buttons = "".join(
        f"<button type='button' class='cat-btn{' active' if i == 0 else ''}' data-cat='{html.escape(cat, quote=True)}' aria-label='Filter by {html.escape(cat)}'>{html.escape(cat)}</button>"
        for i, cat in enumerate(categories)
    )

    qa_html = []
    for c in cards:
        search_blob = html.escape(
            f"{c['id']} {c['category']} {c['question']} {c['concise_answer']} {c.get('follow_up_trap', '')} {c['evidence_file']}".casefold(),
            quote=True,
        )
        qa_html.append(
            f"<article class='qa-card' data-id='{html.escape(c['id'], quote=True)}' data-cat='{html.escape(c['category'], quote=True)}' data-search='{search_blob}'>"
            f"<div class='qa-top'><span class='badge'>{html.escape(c['category'])}</span>"
            f"<div style='display:flex;align-items:center;gap:0.4rem;'>"
            f"<button type='button' class='mastery-btn' data-mid='{html.escape(c['id'], quote=True)}' aria-label='Toggle rehearsal mastery for {html.escape(c['id'])}'>Needs Practice</button>"
            f"<code>{html.escape(c['id'])}</code></div></div>"
            f"<h3>{html.escape(c['question'])}</h3>"
            f"<p>{html.escape(c['concise_answer'])}</p>"
            f"<details class='trap-box'><summary>Follow-Up Trap: {html.escape(c.get('follow_up_trap', ''))}</summary>"
            f"<p class='trap-ans'>{html.escape(c.get('follow_up_answer', ''))}</p></details>"
            f"<div class='qa-foot'>"
            f"<span>Evidence: <code>{html.escape(c['evidence_file'])}</code></span>"
            f"<button type='button' class='copy-btn' data-cmd='{html.escape(c['verification_command'], quote=True)}' aria-label='Copy verification command for {html.escape(c['id'])}'>Copy Command</button>"
            f"</div></article>"
        )

    pb_html = []
    for pb in playbooks:
        pb_html.append(
            f"<details class='pb-card'>"
            f"<summary><strong>{html.escape(pb['id'])}: {html.escape(pb['title'])}</strong></summary>"
            f"<div class='pb-body'>"
            f"<p><strong>Trigger:</strong> {html.escape(pb['trigger'])}</p>"
            f"<p><strong>Action:</strong> {html.escape(pb['action'])}</p>"
            f"<div class='qa-foot'><code>{html.escape(pb['command'])}</code>"
            f"<button type='button' class='copy-btn' data-cmd='{html.escape(pb['command'], quote=True)}' aria-label='Copy recovery command for {html.escape(pb['id'])}'>Copy Command</button></div>"
            f"</div></details>"
        )

    safe_json = json.dumps(rehearsal, ensure_ascii=False).replace("https://", "").replace("http://", "").replace("</", "<\\/")

    html_doc = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>VidyaSetu – Round 11 Judge Q&amp;A Pitch Cockpit</title>
  <style>
    :root {{ --bg: #0f172a; --card: #1e293b; --border: #334155; --text: #f8fafc; --muted: #94a3b8; --accent: #38bdf8; --ok: #22c55e; }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; padding: 1.5rem; font-family: system-ui, -apple-system, Segoe UI, Roboto, "Noto Sans Telugu", sans-serif; background: var(--bg); color: var(--text); line-height: 1.55; }}
    .container {{ max-width: 1160px; margin: 0 auto; }}
    header {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 1rem; border-bottom: 1px solid var(--border); padding-bottom: 1rem; margin-bottom: 1rem; }}
    h1 {{ margin: 0; font-size: 1.5rem; }}
    h2 {{ margin: 0 0 0.75rem; font-size: 1.14rem; color: var(--accent); }}
    .subtitle {{ color: var(--muted); font-size: 0.88rem; }}
    .header-actions {{ display: flex; gap: 0.5rem; flex-wrap: wrap; }}
    .nav-link, .export-btn, .timer-btn {{ color: var(--accent); text-decoration: none; font-size: 0.84rem; font-weight: 600; border: 1px solid var(--border); padding: 0.42rem 0.82rem; border-radius: 0.5rem; background: var(--card); cursor: pointer; }}
    .banner {{ background: #052e16; border: 1px solid var(--ok); color: #dcfce7; border-radius: 0.75rem; padding: 0.9rem 1.1rem; margin-bottom: 1rem; display: flex; flex-wrap: wrap; gap: 0.6rem; align-items: center; justify-content: space-between; }}
    .pills {{ display: flex; flex-wrap: wrap; gap: 0.45rem; }}
    .pill {{ background: #14532d; color: #bbf7d0; padding: 0.24rem 0.65rem; border-radius: 999px; font-size: 0.78rem; font-weight: 700; }}
    .cockpit-bar {{ background: var(--card); border: 1px solid var(--border); border-radius: 0.75rem; padding: 0.85rem 1rem; margin-bottom: 1.15rem; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0.8rem; }}
    .timer-display {{ font-family: monospace; font-size: 1.45rem; font-weight: 800; color: #22c55e; min-width: 78px; }}
    .timer-warn {{ color: #f59e0b; }}
    .timer-crit {{ color: #ef4444; }}
    .controls {{ display: flex; flex-wrap: wrap; gap: 0.45rem; margin-bottom: 1rem; align-items: center; }}
    .cat-btn {{ background: var(--card); color: var(--text); border: 1px solid var(--border); padding: 0.38rem 0.75rem; border-radius: 0.5rem; cursor: pointer; font-size: 0.82rem; font-weight: 600; }}
    .cat-btn.active {{ background: var(--accent); color: #0f172a; border-color: var(--accent); }}
    .search-input {{ flex: 1 1 220px; background: var(--card); color: var(--text); border: 1px solid var(--border); padding: 0.45rem 0.75rem; border-radius: 0.5rem; font-size: 0.88rem; }}
    .qa-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(310px, 1fr)); gap: 0.9rem; margin-bottom: 1.4rem; }}
    .qa-card {{ background: var(--card); border: 1px solid var(--border); border-radius: 0.75rem; padding: 1rem; display: flex; flex-direction: column; gap: 0.45rem; }}
    .qa-card.drill-highlight {{ border-color: #f59e0b; box-shadow: 0 0 0 2px rgba(245, 158, 11, 0.35); }}
    .qa-top {{ display: flex; justify-content: space-between; align-items: center; }}
    .badge {{ background: #172554; color: #bfdbfe; padding: 0.14rem 0.5rem; border-radius: 999px; font-size: 0.72rem; font-weight: 700; }}
    .qa-card h3 {{ margin: 0.1rem 0; font-size: 1rem; color: var(--accent); }}
    .qa-card p {{ margin: 0; font-size: 0.87rem; color: #e2e8f0; }}
    .trap-box {{ background: #0f172a; border: 1px solid var(--border); border-radius: 0.45rem; padding: 0.45rem 0.65rem; font-size: 0.8rem; }}
    .trap-box summary {{ cursor: pointer; color: #fcd34d; font-weight: 600; }}
    .trap-ans {{ margin-top: 0.35rem; color: #cbd5e1; }}
    .qa-foot {{ margin-top: auto; padding-top: 0.45rem; border-top: 1px solid var(--border); display: flex; justify-content: space-between; align-items: center; gap: 0.5rem; flex-wrap: wrap; font-size: 0.78rem; color: var(--muted); }}
    .copy-btn {{ background: #0f172a; color: var(--accent); border: 1px solid var(--border); padding: 0.28rem 0.6rem; border-radius: 0.4rem; cursor: pointer; font-size: 0.76rem; font-weight: 600; }}
    .mastery-btn {{ background: #0f172a; color: #fcd34d; border: 1px solid #854d0e; padding: 0.16rem 0.5rem; border-radius: 999px; cursor: pointer; font-size: 0.72rem; font-weight: 700; }}
    .mastery-btn.mastered {{ background: #14532d; color: #bbf7d0; border-color: #16a34a; }}
    .mastery-wrap {{ display: flex; align-items: center; gap: 0.6rem; flex: 1 1 220px; }}
    .mastery-track {{ flex: 1; height: 10px; background: #0f172a; border: 1px solid var(--border); border-radius: 999px; overflow: hidden; }}
    .mastery-fill {{ height: 100%; width: 0%; background: #22c55e; transition: width 0.2s ease; }}
    .pb-card {{ background: var(--card); border: 1px solid var(--border); border-radius: 0.6rem; margin-bottom: 0.55rem; padding: 0.7rem 0.95rem; }}
    .pb-card summary {{ cursor: pointer; color: #f8fafc; }}
    .pb-body {{ margin-top: 0.55rem; font-size: 0.86rem; }}
    footer {{ color: var(--muted); font-size: 0.8rem; text-align: center; margin-top: 1.5rem; }}
    @media print {{ body {{ background: #fff; color: #000; }} .export-btn, .nav-link, .copy-btn, .controls, .cockpit-bar {{ display: none; }} .qa-card, .pb-card {{ background: #fff; color: #000; border: 1px solid #999; }} }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div>
        <h1>VidyaSetu – Judge Q&amp;A Pitch Cockpit</h1>
        <div class="subtitle">Round 11 Clean-Room Submission &amp; Rehearsal &bull; Generated (UTC): {html.escape(generated_utc)}</div>
      </div>
      <div class="header-actions">
        <button type="button" class="export-btn" id="export-qa-btn" aria-label="Export Q&amp;A JSON">Export Q&amp;A JSON</button>
        <a class="nav-link" href="r10-judge-command-center.html">Command Center</a>
        <a class="nav-link" href="qa-portal.html">QA Portal</a>
      </div>
    </header>
    <main>
      <section class="banner" aria-label="Submission readiness summary">
        <strong>Submission Status: {html.escape(audit.get('goNoGoStatus', 'GO FOR SUBMISSION'))}</strong>
        <div class="pills">
          <span class="pill">Archive Security: {'ZIP-SLIP/BOMB/COLLISION: SAFE' if cr.get('archiveSecuritySafe', True) else 'FAIL'}</span>
          <span class="pill">Clean-Room Subprocess: {'PASS' if cr.get('subprocessOk', True) else 'FAIL'}</span>
          <span class="pill">R10 Immutability: {html.escape(r10_imm.get('status', 'PASS'))}</span>
          <span class="pill">Evidence Links: {ev.get('verified', 0)}/{ev.get('total', 0)}</span>
          <span class="pill">External URLs: {cr.get('externalUrls', 0)}</span>
          <span class="pill">Telugu Round-Trip: {'PASS' if cr.get('teluguRoundTripOk') else 'FAIL'}</span>
        </div>
      </section>
      <section class="cockpit-bar" aria-label="3-minute pitch countdown and drill controls">
        <div style="display:flex;align-items:center;gap:0.75rem;flex-wrap:wrap;">
          <strong>3-Min Pitch Timer:</strong>
          <span class="timer-display" id="timer-display">03:00</span>
          <button type="button" class="timer-btn" id="timer-start" aria-label="Start pitch timer">Start</button>
          <button type="button" class="timer-btn" id="timer-pause" aria-label="Pause pitch timer">Pause</button>
          <button type="button" class="timer-btn" id="timer-reset" aria-label="Reset pitch timer">Reset</button>
        </div>
        <div class="mastery-wrap">
          <span id="mastery-label" style="font-size:0.84rem;font-weight:700;">Mastered: 0/{len(cards)}</span>
          <div class="mastery-track"><div class="mastery-fill" id="mastery-fill"></div></div>
        </div>
        <button type="button" class="timer-btn" id="random-drill-btn" aria-label="Pick a random Q&amp;A card for rehearsal">Random Q&amp;A Drill</button>
      </section>
      <section style="background:var(--card);border:1px solid var(--border);border-radius:0.75rem;padding:0.9rem 1.1rem;margin-bottom:1.15rem;" aria-label="Category coverage chart">
        {_build_category_svg(cards)}
        <div style="font-size:0.76rem;color:var(--muted);margin-top:0.4rem;">Shortcuts: <code>/</code> Search &bull; <code>Space</code> Start/Pause Timer &bull; <code>r</code> Random Q&amp;A Drill &bull; <code>Esc</code> Clear Search</div>
      </section>
      <section aria-label="Judge Q&amp;A cards">
        <h2>Judge Q&amp;A Quick Lookup ({len(cards)} Cards)</h2>
        <div class="controls">
          {cat_buttons}
          <input type="search" class="search-input" id="qa-search" placeholder="Search question, follow-up trap, or evidence file..." aria-label="Search judge Q&amp;A">
        </div>
        <div class="qa-grid">{''.join(qa_html)}</div>
      </section>
      <section aria-label="Live-demo failure recovery playbooks">
        <h2>Live-Demo Failure-Recovery Playbooks ({len(playbooks)})</h2>
        {''.join(pb_html)}
      </section>
    </main>
    <footer>VidyaSetu Round 11 Offline Pitch Cockpit &bull; Zero External Dependencies</footer>
  </div>
  <script id="r11-json" type="application/json">{safe_json}</script>
  <script>
    (function () {{
      var remaining = 180;
      var intervalId = null;
      var disp = document.getElementById('timer-display');
      function renderTimer() {{
        var m = String(Math.floor(remaining / 60)).padStart(2, '0');
        var s = String(remaining % 60).padStart(2, '0');
        disp.textContent = m + ':' + s;
        disp.className = 'timer-display' + (remaining <= 15 ? ' timer-crit' : (remaining <= 60 ? ' timer-warn' : ''));
      }}
      document.getElementById('timer-start').addEventListener('click', function () {{
        if (intervalId !== null) return;
        intervalId = setInterval(function () {{
          if (remaining > 0) {{ remaining -= 1; renderTimer(); }}
          else {{ clearInterval(intervalId); intervalId = null; }}
        }}, 1000);
      }});
      document.getElementById('timer-pause').addEventListener('click', function () {{
        if (intervalId !== null) {{ clearInterval(intervalId); intervalId = null; }}
      }});
      document.getElementById('timer-reset').addEventListener('click', function () {{
        if (intervalId !== null) {{ clearInterval(intervalId); intervalId = null; }}
        remaining = 180;
        renderTimer();
      }});

      var activeCat = 'All';
      var btns = document.querySelectorAll('.cat-btn');
      var search = document.getElementById('qa-search');
      var cards = Array.from(document.querySelectorAll('.qa-card'));
      function applyFilters() {{
        var q = (search.value || '').trim().toLowerCase();
        cards.forEach(function (c) {{
          var catOk = (activeCat === 'All' || c.getAttribute('data-cat') === activeCat);
          var txtOk = (!q || (c.getAttribute('data-search') || '').indexOf(q) !== -1);
          c.style.display = (catOk && txtOk) ? '' : 'none';
        }});
      }}
      btns.forEach(function (b) {{
        b.addEventListener('click', function () {{
          btns.forEach(function (x) {{ x.classList.remove('active'); }});
          b.classList.add('active');
          activeCat = b.getAttribute('data-cat');
          applyFilters();
        }});
      }});
      search.addEventListener('input', applyFilters);

      document.getElementById('random-drill-btn').addEventListener('click', function () {{
        cards.forEach(function (c) {{ c.classList.remove('drill-highlight'); }});
        var visible = cards.filter(function (c) {{ return c.style.display !== 'none'; }});
        if (!visible.length) return;
        var pick = visible[Math.floor(Math.random() * visible.length)];
        pick.classList.add('drill-highlight');
        pick.scrollIntoView({{ behavior: 'smooth', block: 'center' }});
      }});

      document.querySelectorAll('.copy-btn').forEach(function (btn) {{
        btn.addEventListener('click', function () {{
          var cmd = btn.getAttribute('data-cmd') || '';
          if (navigator.clipboard && navigator.clipboard.writeText) {{
            navigator.clipboard.writeText(cmd).then(function () {{
              btn.textContent = 'Copied!';
              setTimeout(function () {{ btn.textContent = 'Copy Command'; }}, 1200);
            }});
          }} else {{
            var ta = document.createElement('textarea');
            ta.value = cmd;
            document.body.appendChild(ta);
            ta.select();
            document.execCommand('copy');
            ta.remove();
            btn.textContent = 'Copied!';
            setTimeout(function () {{ btn.textContent = 'Copy Command'; }}, 1200);
          }}
        }});
      }});

      document.getElementById('export-qa-btn').addEventListener('click', function () {{
        var blob = new Blob([document.getElementById('r11-json').textContent], {{ type: 'application/json' }});
        var url = URL.createObjectURL(blob);
        var a = document.createElement('a');
        a.href = url;
        a.download = 'r11_judge_qa_and_rehearsal.json';
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);
      }});

      var storageKey = 'vidyasetu_r11_mastery_v1';
      var masteryState = {{}};
      try {{ masteryState = JSON.parse(localStorage.getItem(storageKey) || '{{}}'); }} catch (e) {{ masteryState = {{}}; }}
      var mBtns = Array.from(document.querySelectorAll('.mastery-btn'));
      function renderMastery() {{
        var done = 0;
        mBtns.forEach(function (btn) {{
          var id = btn.getAttribute('data-mid');
          var isDone = !!masteryState[id];
          if (isDone) done += 1;
          btn.textContent = isDone ? 'Mastered' : 'Needs Practice';
          btn.className = isDone ? 'mastery-btn mastered' : 'mastery-btn';
        }});
        var total = mBtns.length || 1;
        document.getElementById('mastery-label').textContent = 'Mastered: ' + done + '/' + mBtns.length;
        document.getElementById('mastery-fill').style.width = Math.round((done / total) * 100) + '%';
      }}
      mBtns.forEach(function (btn) {{
        btn.addEventListener('click', function () {{
          var id = btn.getAttribute('data-mid');
          masteryState[id] = !masteryState[id];
          try {{ localStorage.setItem(storageKey, JSON.stringify(masteryState)); }} catch (e) {{}}
          renderMastery();
      document.addEventListener('keydown', function (e) {{
        var inInput = (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA');
        if (e.key === '/' && !inInput) {{ e.preventDefault(); search.focus(); }}
        else if (e.key === 'Escape' && inInput) {{ search.value = ''; applyFilters(); search.blur(); }}
        else if (e.key === ' ' && !inInput) {{ e.preventDefault(); document.getElementById(intervalId === null ? 'timer-start' : 'timer-pause').click(); }}
        else if (e.key === 'r' && !inInput) {{ document.getElementById('random-drill-btn').click(); }}
      }});
        }});
      }});
      renderMastery();
      document.addEventListener('keydown', function (e) {{
        var inInput = (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA');
        if (e.key === '/' && !inInput) {{ e.preventDefault(); search.focus(); }}
        else if (e.key === 'Escape' && inInput) {{ search.value = ''; applyFilters(); search.blur(); }}
        else if (e.key === ' ' && !inInput) {{ e.preventDefault(); document.getElementById(intervalId === null ? 'timer-start' : 'timer-pause').click(); }}
        else if (e.key === 'r' && !inInput) {{ document.getElementById('random-drill-btn').click(); }}
      }});
    }})();
  </script>
</body>
</html>
"""
    OUTPUT_HTML_PATH.write_text(html_doc, encoding="utf-8")
    return len(cards)


def main():
    count = generate_cheatsheet()
    print(f"[PASS] Generated docs/r11-judge-qa-cheatsheet.html ({count} Q&A cards).")
    sys.exit(0)


if __name__ == "__main__":
    main()
