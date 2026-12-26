# VidyaSetu – Top 10 Hackathon Demo Risks & Mitigations

Use this pre-judging QA checklist to catch common offline-first and AI demo failures before presenting VidyaSetu.

| # | Risk | Impact | Mitigation Strategy | Quick Pre-Demo QA Check |
| :--- | :--- | :--- | :--- | :--- |
| 1 | **Live Wi-Fi drops during demo** | Online features stall or fail mid-presentation. | Keep Vault, Quizzes, and Insights 100% IndexedDB-backed; demonstrate offline mode intentionally. | Turn on Airplane Mode and reload the app; verify lessons and quizzes open in < 1 s. |
| 2 | **Duplicate sync records on reconnect** | Inflated completion/attempt counts in SQLite. | Enforce client-generated `event_id` + SQLite `UNIQUE` constraint on `/api/sync`. | Click "Sync Now" twice or replay `qa-evt-dup-100`; verify row count stays `1`. |
| 3 | **Stale Service Worker cache** | Judges see outdated UI or broken assets after a hotfix. | Version Service Worker cache names and test hard-refresh / update flow. | Open DevTools -> Application -> Service Workers and confirm latest build is active. |
| 4 | **AI API quota / timeout error** | AI chat throws unhandled 500 or blank screen. | Wrap Flask AI proxy with timeout + `503` JSON fallback pointing to cached Key Concepts. | Test AI chat with Wi-Fi off and confirm friendly fallback card renders cleanly. |
| 5 | **Telugu font / conjunct clipping** | Telugu words or `CO₂` subscripts render as boxes or overlap. | Use system Telugu fallback fonts and `line-height >= 1.6`; zero external font CDN dependency. | Open `SCI-G8-TE-001` on `360px` mobile viewport and inspect all headings/equations. |
| 6 | **Out-of-order sync overwrites `completed`** | Older `in_progress` event erases `completed` state. | Apply monotonic status precedence (`completed > in_progress > not_started`) on merge. | Run `test_offline_and_sync_contracts.py` and verify `TC-021`. |
| 7 | **API key accidentally exposed in frontend** | Security/privacy violation in code review or bundle. | Keep `GEMINI_API_KEY` / `GROQ_API_KEY` strictly in server `.env` (gitignored). | Search frontend `src/` and `dist/` for `API_KEY` before committing. |
| 8 | **Broken `lessonId` link between quizzes and lessons** | Quiz submission fails to update lesson mastery. | Cross-validate `quizzes.json` against `lessons.json` on every edit. | Run `python scripts/run_qa_checks.py` and confirm exit code `0`. |
| 9 | **Slow 3G causes infinite loading spinner** | App hangs when network is flaky rather than fully offline. | Set short fetch timeouts and serve cached IndexedDB data first. | Throttle DevTools to Slow 3G, open Vault, and confirm immediate cached render. |
| 10 | **XSS or crash from unexpected user notes** | Script tags or empty strings break lesson view or sync. | Reject whitespace-only notes and rely on React text escaping (no `dangerouslySetInnerHTML`). | Enter `<script>alert(1)</script>` in study notes and verify literal text rendering. |
