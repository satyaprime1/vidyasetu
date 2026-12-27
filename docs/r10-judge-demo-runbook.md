# VidyaSetu – Round 10 Judge Demo Walkthrough & QA Runbook

**Presenter QA Lead:** Sai Harshini Eemani (Team HEXO ELITE)
**Focus:** Verifiable offline-first quality assurance, conflict-safe sync, bilingual Telugu/English grounding, and release readiness.

---

## 1. 3-Minute Live Demo Sequence (100% Offline, Zero Wi-Fi Needed)

1. **0:00 – 0:30 | Open `docs/r10-judge-command-center.html`**
   - Highlight the **CERTIFIED FOR DEMO** banner, **0 External URLs** badge, **CLEAN** secret scan, and **Release SHA-256 Fingerprint**.
   - Point out the **Rounds 1–10 Progress Bar** covering content, sync, HTTP integration, and AI safety.
2. **0:30 – 1:05 | Click into `docs/r7-conflict-timeline.html`**
   - Show **100/100 shuffled seeds converging** to the exact same canonical SHA-256 hash.
   - Highlight **CRDT Laws (Idempotent / Commutative / Associative)**, **5× duplicate replay**, **poison-pill dead-letter isolation**, and **Telugu NFC normalization**.
3. **1:05 – 1:40 | Click into `docs/r8-integration-dashboard.html`**
   - Show real TCP/IP loopback socket verification: **15/15 endpoints PASS**, **p50/p95 latency SVG chart**, **raw vs gzipped wire sizes** (`ETag`/`304` saved `89 KB`), **16-thread concurrent burst (`1/16` mutated)**, **tenant isolation**, **tampered replay (`409`)**, and **restart durability**.
4. **1:40 – 2:15 | Click into `docs/r9-insights-dashboard.html`**
   - Toggle the **10 synthetic learner cohorts** (highlight **IST/UTC Midnight Streak**, **Equal-Accuracy Tie-Break**, and **Late-Retry Regression Guard**).
   - Filter the audit table across **24 paired EN/TE grounding checks**, **16 red-team injection cases**, and **8 uncertainty (`[outside_scope]`) boundaries**.
5. **2:15 – 3:00 | Click into `docs/bilingual-glossary.html` & Run One Command**
   - Show crisp Telugu Unicode (`U+0C00–U+0C7F`) rendering and zero external font/CDN dependency.
   - Mention the single command for teammates or judges to verify everything live:
     ```powershell
     python -B scripts/run_qa_checks.py
     ```
   - **5-Second Tamper-Proof Live Trick:** Run `python -B scripts/verify_r10_release_freeze.py --verify-manifest` to show every R1–R9 artifact re-hashed live as `[MATCH]`.

---

## 2. Five Likely Judge Q&A Prompts (Evidence-Backed)

1. **Q: How do you prove VidyaSetu really works offline?**
   - *A:* Every generated dashboard (`12` HTML files in `docs/`) and all `13` `sample_data/*.json` files are automatically audited for **0 external `http://`/`https://` URLs**. Core learning data is `156.32 KB` raw / `29.54 KB` gzipped (`~0.60s` on Regular 3G).
2. **Q: What prevents duplicate progress or lost notes when village internet flaps?**
   - *A:* Our Round 7 verifier proves CRDT merge laws, **5× replay deduplication**, **10-event drop/resume equivalence**, **dead-letter poison-pill isolation**, and **100/100 shuffled-seed SHA-256 convergence**.
3. **Q: How do you ensure Telugu script never breaks across storage and sync?**
   - *A:* Automated checks verify genuine Telugu Unicode (`U+0C00–U+0C7F`), NFC normalization equality, and byte-exact survival across JSON round-trips, simulated sync retries, and real TCP/IP HTTP responses.
4. **Q: How do you stop the AI assistant from hallucinating or leaking keys?**
   - *A:* Round 9 tests **24 paired EN/TE grounding prompts** (verified verbatim against `lessons.json`), **16 red-team injection attacks** (including code-switched and zero-width obfuscated prompts), **8 `[outside_scope]` uncertainty boundaries**, and automated secret scanning (**0 leaks**).
5. **Q: Are teammates' live Flask endpoints tested yet?**
   - *A:* On branch `Harshini`, `frontend/` and `backend/` are marked **Pending Merge**. Our Round 8 harness already runs the full suite over real TCP/IP loopback sockets and is ready for one-line live cutover with `python -B scripts/verify_r8_live_integration.py --base-url http://localhost:5000 --compare-to-loopback`.
6. **Q: How do you prove your QA results are reproducible and zero-flake?**
   - *A:* Round 10 executes core deterministic verifiers (`verify_r7_conflict_sync.py` and `verify_r9_ai_and_insights.py`) **twice in a row** and proves identical canonical SHA-256 hashes (ignoring wall-clock timestamps), pinned inside `docs/r10-release-manifest.json`.

---

## 3. Emergency Offline Fallback Checklist (If Venue Wi-Fi Drops)
- [ ] Open `docs/r10-judge-command-center.html` directly from local disk (`file:///`).
- [ ] Confirm browser stays functional with Wi-Fi **OFF** (zero CDN fonts/scripts needed).
- [ ] Use `docs/content-preview.html` and `docs/study-packet.html` for live Class 8 bilingual lesson/quiz demos.
- [ ] Run `python -B scripts/run_qa_checks.py` locally (Python stdlib only — zero `pip` or internet required).
