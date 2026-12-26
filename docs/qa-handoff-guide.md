# VidyaSetu – QA Handoff Guide (Team Reference)

Use this 1-page guide to verify lesson/quiz data, inspect bilingual content offline, and check API/UI integration contracts.

## 1. Run All QA Checks in One Command
From the repository root:
```powershell
python -B scripts/run_qa_checks.py
```
This runs all **4 validators** (`audit_content_quality.py`, `audit_offline_readiness.py`, `validate_lessons.py`, `validate_quizzes.py`) and all **42 unit tests** in `tests/`, and refreshes:
- [docs/qa-dashboard.html](file:///c:/Users/nagac/Downloads/Vidyasetu/docs/qa-dashboard.html) (offline QA metrics dashboard)
- [docs/qa-summary.json](file:///c:/Users/nagac/Downloads/Vidyasetu/docs/qa-summary.json) (machine-readable QA summary)
- [docs/content-preview.html](file:///c:/Users/nagac/Downloads/Vidyasetu/docs/content-preview.html) (interactive offline lesson & quiz QA previewer)
- [docs/study-packet.html](file:///c:/Users/nagac/Downloads/Vidyasetu/docs/study-packet.html) (offline bilingual flashcards & printable Class 8 study packet)
- [docs/latest-qa-report.md](file:///c:/Users/nagac/Downloads/Vidyasetu/docs/latest-qa-report.md)

## 2. Role-Specific Handoff Notes
- **Satya (Team Lead & Sync):**
  - Open `docs/qa-dashboard.html` in any browser (offline-ready) for current pass/fail counts and low-bandwidth bundle size (`156.32 KB` / `500 KB` budget).
  - Use `sample_data/qa_sync_fixtures.json` and `sample_data/progress_persistence_scenarios.json` to test `POST /api/sync` idempotency (`event_id`) and monotonic conflict resolution.
- **Charan (Backend – Flask + SQLite):**
  - Load `sample_data/lessons.json` (`10` lessons) and `sample_data/quizzes.json` (`24` MCQs) using exact field names in `docs/lesson-data-schema.md`.
  - Verify `GET /api/lessons`, `GET /api/lessons/:id` (`404` on missing IDs), and `/api/progress` against `docs/r3-integration-checklist.md` and `docs/r5-progress-qa-report.md`.
- **Nihitha (Frontend – React + Vite + PWA + IndexedDB):**
  - Open `docs/content-preview.html` directly in a browser (works offline) to inspect expected Telugu Unicode rendering, search/filter behavior, and quiz explanations.
  - Follow `docs/accessibility-usability-checklist.md` for `360px` mobile responsiveness, `lang="te"`, and `line-height >= 1.6`.
