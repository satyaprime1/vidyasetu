# VidyaSetu – Judge QA Evidence Pack

**Team HEXO ELITE** | **QA & Content Verification:** Sai Harshini Eemani | **Python stdlib only — zero external dependencies**

---

## 1. Verified Content & QA Coverage
- **Bilingual Class 8 Lessons ([sample_data/lessons.json](file:///c:/Users/nagac/Downloads/Vidyasetu/sample_data/lessons.json)):** **`10` lessons** (`5` English + `5` Telugu Unicode `U+0C00–U+0C7F`) across Science, Mathematics, and Environmental Science (illustrative sample content, not official textbook material).
- **Reusable Quiz Bank ([sample_data/quizzes.json](file:///c:/Users/nagac/Downloads/Vidyasetu/sample_data/quizzes.json)):** **`24` MCQs** (`12` EN + `12` TE) across 3 difficulty tiers; **`54` total MCQs** audited (`0` duplicate options, `29.6%` max answer-key share, `0.970` avg Telugu script ratio).
- **QA Scenario & Fixture Datasets (`sample_data/*.json`):**
  - Offline cache & failure scenarios: **`5`** (`offline_cache_scenarios.json`)
  - Local progress & persistence scenarios: **`7`** (`progress_persistence_scenarios.json`)
  - Sync stress events across 4 batches: **`45`** (`sync_stress_scenarios.json`)
  - AI fallback, grounding & safety scenarios: **`30`** (`ai_fallback_eval_bank.json`, `0` hardcoded secrets)
- **QA Test Matrix ([docs/qa-test-matrix.md](file:///c:/Users/nagac/Downloads/Vidyasetu/docs/qa-test-matrix.md)):** **`93` documented test cases** (`TC-001`–`TC-093`).
- **Automated Verification (`python -B scripts/run_qa_checks.py`):** **`8/8` checks PASS**, **`67/67` unit tests PASS** (exit code `0`).

---

## 2. Low-Bandwidth Payload & Load-Time Proof
From [docs/a11y-performance-metrics.json](file:///c:/Users/nagac/Downloads/Vidyasetu/docs/a11y-performance-metrics.json):
- **Core Learning Bundle (`lessons.json` + `quizzes.json`):**
  - Raw size: **`156.32 KB`** (`160,069` bytes — **31.3%** of `500 KB` budget)
  - Gzipped size: **`29.54 KB`** (**~81% compression savings**)
  - Estimated download time (gzipped): **Slow 2G (`50 kbps`): `4.84s`** | **Regular 3G (`400 kbps`): `0.60s`** | **Fast 4G (`4 Mbps`): `< 0.1s`**
- **External Dependencies:** **`0` external URLs**, **`0` CDN scripts**, **`0` external fonts** across all `6` HTML artifacts and `7` JSON files.

---

## 3. Offline Interactive HTML Artifacts for Judges (Open Directly via `file://`)
1. [docs/qa-dashboard.html](file:///c:/Users/nagac/Downloads/Vidyasetu/docs/qa-dashboard.html) — Central offline QA dashboard linking to all other tools and live pass/fail metrics.
2. [docs/content-preview.html](file:///c:/Users/nagac/Downloads/Vidyasetu/docs/content-preview.html) — Bilingual lesson reader, live EN/TE search, and interactive MCQ checker.
3. [docs/study-packet.html](file:///c:/Users/nagac/Downloads/Vidyasetu/docs/study-packet.html) — `76` interactive flip-cards & `10` print-friendly Class 8 summary sheets (`@media print`).
4. [docs/student-progress-demo.html](file:///c:/Users/nagac/Downloads/Vidyasetu/docs/student-progress-demo.html) — Visual simulated student progress report, Telugu notes, attempt math, and duplicate-click log.
5. [docs/sync-qa-visualizer.html](file:///c:/Users/nagac/Downloads/Vidyasetu/docs/sync-qa-visualizer.html) — Interactive filterable trace of `50` conflict-safe sync reconciliation rows.
6. [docs/ai-fallback-qa-simulator.html](file:///c:/Users/nagac/Downloads/Vidyasetu/docs/ai-fallback-qa-simulator.html) — Filterable inspector of `30` grounded Q&A, `[offline_fallback]`, and safety scenarios.
