# VidyaSetu – QA Test Case Matrix (54 Test Cases)

| Metadata | Details |
| :--- | :--- |
| **Project** | VidyaSetu – Offline-First AI Learning Companion |
| **QA Owner** | Sai Harshini Eemani |
| **Total Test Cases** | 54 (`TC-001` through `TC-054`, 9 per module) |
| **Status Legend** | `Ready to Run` = Automated locally now \| `Pending Feature` = Awaiting Frontend/Backend integration |

---

## 1. Offline Learning Vault (`TC-001` – `TC-009`)

| Test ID | Req ID | Module | Precondition | Steps | Expected Result | Priority | Owner | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `TC-001` | `FR-1.1` | Offline Vault | App loaded online once; Service Worker active. | 1. Open Vault.<br>2. Enable Airplane Mode / DevTools Offline. | All 10 cached lessons remain visible with zero network errors. | P0 | Charan | Pending Feature |
| `TC-002` | `FR-1.4` | Offline Vault | Device is offline; browser tab closed. | 1. Reopen PWA URL while offline.<br>2. Wait for startup. | App shell loads from Service Worker cache without browser error page. | P0 | Charan | Pending Feature |
| `TC-003` | `FR-1.3` | Offline Vault | Device offline; `SCI-G8-EN-001` cached. | 1. Open `SCI-G8-EN-001`.<br>2. Scroll sections, glossary, examples, summary. | All text, `CO₂`/`H₂O` subscripts, and illustrative notice render offline. | P0 | Charan | Pending Feature |
| `TC-004` | `FR-1.3` | Offline Vault | Device offline; `SCI-G8-TE-001` cached. | 1. Filter to Telugu.<br>2. Open `SCI-G8-TE-001`. | Telugu Unicode sections and glossary render without missing glyphs. | P0 | Charan | Pending Feature |
| `TC-005` | `FR-1.2` | Offline Vault | Vault holds Science, Math, and EVS lessons. | 1. Filter Subject = `Mathematics`.<br>2. Filter Language = `Telugu`. | Only `MATH-G8-TE-001` displays instantaneously offline. | P1 | Charan | Pending Feature |
| `TC-006` | `FR-1.2` | Offline Vault | Paired lessons share `translationGroupId`. | 1. Open `SCI-G8-EN-002`.<br>2. Tap "Switch to Telugu". | Navigates offline to `SCI-G8-TE-002` cleanly. | P1 | Charan | Pending Feature |
| `TC-007` | `FR-1.1` | Offline Vault | IndexedDB cache manually cleared while offline. | 1. Clear site IndexedDB.<br>2. Reload app offline. | Graceful empty/recovery prompt appears ("Reconnect to download lessons") instead of blank crash. | P1 | Charan | Pending Feature |
| `TC-008` | `NFR-1` | Offline Vault | Lesson JSON references missing local asset or empty image. | 1. Load lesson bundle in Vault. | Text content renders cleanly with zero broken-image icons or external network calls. | P1 | Harshini | Ready to Run |
| `TC-009` | `FR-1.5` | Offline Vault | App is open on mobile viewport. | 1. Toggle network Online -> Offline -> Online. | Status badge updates dynamically between `Online` and `Offline`. | P1 | Charan | Pending Feature |

---

## 2. Local Progress Engine (`TC-010` – `TC-018`)

| Test ID | Req ID | Module | Precondition | Steps | Expected Result | Priority | Owner | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `TC-010` | `FR-2.1` | Local Progress | Device offline; `SCI-G8-EN-001` is `not_started`. | 1. Open `SCI-G8-EN-001`.<br>2. Check IndexedDB `progress`. | Status updates to `in_progress` locally before any network call. | P0 | Charan | Pending Feature |
| `TC-011` | `FR-2.1` | Local Progress | Device offline; student reading `SCI-G8-EN-001`. | 1. Tap "Mark Complete".<br>2. Hard refresh offline. | Status remains `completed` after reload. | P0 | Charan | Pending Feature |
| `TC-012` | `FR-2.2` | Local Progress | Device offline; lesson quiz open. | 1. Select 2 right, 1 wrong.<br>2. Submit quiz. | Client grades locally (`2/3`) and displays all 3 explanations. | P0 | Charan | Pending Feature |
| `TC-013` | `FR-2.4` | Local Progress | Quiz submitted offline. | 1. Close browser completely.<br>2. Reopen app offline. | Quiz score, attempt record, and UTC timestamp persist in IndexedDB. | P0 | Charan | Pending Feature |
| `TC-014` | `FR-2.3` | Local Progress | Device offline; `MATH-G8-TE-001` open. | 1. Save Telugu study note.<br>2. Refresh page offline. | Saved Telugu UTF-8 note reloads intact. | P1 | Charan | Pending Feature |
| `TC-015` | `FR-2.3` | Local Progress | Student retakes quiz offline. | 1. Score `1/3`, then retake and score `3/3`. | Both attempts saved as separate append-only events with unique `eventId`s. | P1 | Charan | Pending Feature |
| `TC-016` | `FR-2.2` | Local Progress | `quizzes.json` cached locally. | 1. Filter `challenging` questions for `EVS-G8-EN-001`.<br>2. Answer and submit. | Evaluates locally with explanation using cached quiz bank. | P1 | Harshini | Ready to Run |
| `TC-017` | `NFR-3` | Local Progress | Device offline; local write interrupted. | 1. Inspect IndexedDB transaction atomicity on quiz submit. | Progress and `sync_queue` entries commit together or roll back cleanly. | P1 | Charan | Pending Feature |
| `TC-018` | `FR-2.3` | Local Progress | Student spends 10 mins reading offline. | 1. Complete lesson.<br>2. Inspect recorded timestamp & duration. | Valid ISO-8601 UTC timestamp and duration stored locally. | P2 | Charan | Pending Feature |

---

## 3. Conflict-Safe Synchronization (`TC-019` – `TC-027`)

| Test ID | Req ID | Module | Precondition | Steps | Expected Result | Priority | Owner | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `TC-019` | `FR-3.1` | Sync Engine | 3 events queued in IndexedDB while offline. | 1. Reconnect to internet.<br>2. Click "Sync Now". | Queued events post in chronological order to `POST /api/sync` and mark `synced`. | P0 | Satya | Pending Feature |
| `TC-020` | `FR-3.3` | Sync Engine | `qa-evt-dup-100` already synced. | 1. Replay identical `qa-evt-dup-100` payload. | Backend deduplicates by `event_id`; zero duplicate rows in SQLite. | P0 | Satya | Ready to Run |
| `TC-021` | `FR-3.4` | Sync Engine | Server has `completed` (00:25Z); client sends `in_progress` (00:15Z). | 1. Sync out-of-order batch.<br>2. Query server status. | Monotonic precedence keeps `completed` (`completed > in_progress > not_started`). | P0 | Satya | Ready to Run |
| `TC-022` | `FR-3.5` | Sync Engine | 5 queued events; network drops mid-sync. | 1. Sync 2 events.<br>2. Drop connection before remaining 3. | First 2 mark `synced`; remaining 3 stay `pending` for retry. | P0 | Satya | Pending Feature |
| `TC-023` | `FR-3.4` | Sync Engine | Client clock skewed 1 hour behind server. | 1. Submit `completed` event with older client clock.<br>2. Sync to backend. | Monotonic status rule still preserves `completed` over `in_progress`. | P1 | Satya | Pending Feature |
| `TC-024` | `FR-3.2` | Sync Engine | Network reconnects automatically while app open. | 1. Restore Wi-Fi.<br>2. Observe `online` event listener. | Auto-sync triggers once without duplicate concurrent requests. | P1 | Charan | Pending Feature |
| `TC-025` | `FR-3.5` | Sync Engine | Batch contains 1 valid + 1 invalid `lesson_id` (`interruptedBatch`). | 1. POST `interruptedBatch` to `/api/sync`. | Valid record accepted; invalid record rejected with clear error reason. | P1 | Satya | Ready to Run |
| `TC-026` | `FR-3.2` | Sync Engine | Outbound queue is empty (`0` pending). | 1. Tap "Sync Now" while online. | Displays "All progress up to date" without redundant server writes. | P2 | Charan | Pending Feature |
| `TC-027` | `FR-3.5` | Sync Engine | Flask `/api/sync` returns HTTP `500`. | 1. Simulate server `500`.<br>2. Check queue state. | Pending events remain untouched in IndexedDB with retry prompt. | P1 | Satya | Pending Feature |

---

## 4. Telugu & English AI Assistant (`TC-028` – `TC-036`)

| Test ID | Req ID | Module | Precondition | Steps | Expected Result | Priority | Owner | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `TC-028` | `FR-4.1` | AI Assistant | Online; `SCI-G8-TE-001` open. | 1. Ask a Photosynthesis question in Telugu.<br>2. Submit. | Replies in clear Class 8 Telugu Unicode grounded in lesson concepts. | P0 | Nihitha | Pending Feature |
| `TC-029` | `FR-4.3` | AI Assistant | Online; `MATH-G8-EN-001` open. | 1. Ask about transposition in English.<br>2. Submit. | Replies in simple Class 8 English with step-by-step explanation. | P0 | Nihitha | Pending Feature |
| `TC-030` | `FR-4.4` | AI Assistant | Device **offline**; `SCI-G8-EN-002` open. | 1. Open AI tab.<br>2. Try asking a question. | Shows offline notice and links to cached Key Concepts and Summary. | P0 | Nihitha | Pending Feature |
| `TC-031` | `FR-4.4` | AI Assistant | Online; AI API times out or returns `503`. | 1. Submit prompt during simulated API timeout. | Graceful fallback message displays; lessons and quizzes remain usable. | P0 | Nihitha | Pending Feature |
| `TC-032` | `FR-4.1` | AI Assistant | Prompt input is empty or spaces `"   "`. | 1. Tap Send. | Client blocks empty submission; no wasted backend API call. | P1 | Charan | Pending Feature |
| `TC-033` | `FR-4.3` | AI Assistant | Student switches lesson from English to Telugu. | 1. Toggle language to `te`.<br>2. Tap quick prompt. | AI context updates to Telugu `languageCode: "te"` and responds in Telugu. | P1 | Nihitha | Pending Feature |
| `TC-034` | `FR-4.5` | AI Assistant | Online; quick-prompt chips visible. | 1. Tap "Explain simply" or "Daily-life example". | Sends structured lesson-grounded prompt and displays concise answer. | P1 | Nihitha | Pending Feature |
| `TC-035` | `FR-4.3` | AI Assistant | Student submits wrong MCQ answer and asks AI why. | 1. Ask AI about the wrong option. | Encouraging tone; explains misconception using `keyConcepts` without fake citations. | P1 | Nihitha | Pending Feature |
| `TC-036` | `NFR-6` | AI Assistant | Backend configured with `GEMINI_API_KEY` env var. | 1. Inspect network responses and frontend bundle. | API key never appears in frontend code, network payloads, or error logs. | P0 | Nihitha | Pending Feature |

---

## 5. Learning Insights Dashboard (`TC-037` – `TC-045`)

| Test ID | Req ID | Module | Precondition | Steps | Expected Result | Priority | Owner | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `TC-037` | `FR-5.1` | Learning Insights | Offline; 2 lessons completed, 1 in progress out of 10. | 1. Open Insights Dashboard. | Displays `2/10` (`20%`) completed and `1` in-progress from IndexedDB. | P0 | Charan | Pending Feature |
| `TC-038` | `FR-5.1` | Learning Insights | Offline; quiz scores `3/3` and `1/3`. | 1. Open Insights Dashboard. | Average quiz accuracy shows `67%` (`4/6`) accurately. | P0 | Charan | Pending Feature |
| `TC-039` | `FR-5.2` | Learning Insights | Score `1/3` on `MATH-G8-EN-001`. | 1. View topic recommendations. | `Linear Equations` displays "Review Recommended" flag. | P1 | Charan | Pending Feature |
| `TC-040` | `FR-5.1` | Learning Insights | Completed lessons have `15` and `20` `estimatedMinutes`. | 1. Check total study time card. | Displays `35 mins` accurately. | P1 | Charan | Pending Feature |
| `TC-041` | `FR-5.3` | Learning Insights | 2 events `pending`, 3 events `synced`. | 1. Check sync summary widget. | Shows `2 pending` and accurate last synced UTC/local time. | P1 | Charan | Pending Feature |
| `TC-042` | `FR-5.4` | Learning Insights | 2 attempts recorded on `SCI-G8-EN-001` (`1/3`, `3/3`). | 1. Open lesson attempt history. | Shows chronological improvement (`1/3 -> 3/3`). | P2 | Charan | Pending Feature |
| `TC-043` | `FR-5.1` | Learning Insights | Fresh user with 0 completed lessons/quizzes. | 1. Open Insights Dashboard. | Clean zero-state (`0%`, `0 mins`) without `NaN` or division-by-zero errors. | P1 | Charan | Pending Feature |
| `TC-044` | `FR-5.1` | Learning Insights | Student studies consecutive days offline. | 1. Complete lessons on Day 1 and Day 2.<br>2. Check streak counter. | Streak increments accurately using local UTC/date boundaries. | P2 | Charan | Pending Feature |
| `TC-045` | `NFR-4` | Learning Insights | Telugu UI mode on `360px` mobile screen. | 1. Open Insights with Telugu topic titles. | Cards wrap cleanly with zero horizontal overflow. | P1 | Charan | Pending Feature |

---

## 6. Edge Cases, Resilience & Input Safety (`TC-046` – `TC-054`)

| Test ID | Req ID | Module | Precondition | Steps | Expected Result | Priority | Owner | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `TC-046` | `NFR-6` | Edge & Security | Empty/whitespace study note (`"   "`). | 1. Attempt to save whitespace note. | Rejected cleanly with validation feedback. | P1 | Harshini | Ready to Run |
| `TC-047` | `NFR-6` | Edge & Security | Oversized 50 KB prompt or note submitted. | 1. Paste oversized text into AI chat or note. | Client/server enforces safe length limit without hanging UI. | P2 | Satya | Pending Feature |
| `TC-048` | `NFR-6` | Edge & Security | URL requests `/lessons/INVALID-999`. | 1. Navigate to invalid lesson route. | Friendly "Lesson not found" view with back button to Vault. | P1 | Charan | Pending Feature |
| `TC-049` | `NFR-3` | Edge & Security | Malformed JSON `{bad json` sent to validator or `/api/sync`. | 1. Run validator / POST malformed JSON. | Rejected with `400 Bad Request` / non-zero exit and zero data corruption. | P0 | Harshini | Ready to Run |
| `TC-050` | `NFR-2` | Edge & Security | IndexedDB `QuotaExceededError` simulated. | 1. Trigger storage full during local write. | App catches error and prompts user to clear space safely. | P2 | Charan | Pending Feature |
| `TC-051` | `NFR-6` | Edge & Security | XSS payload `<script>alert(1)</script>` entered in notes/AI chat. | 1. Save note and render lesson view. | Escaped as literal text; zero script execution. | P0 | Charan | Pending Feature |
| `TC-052` | `NFR-1` | Edge & Security | Slow 3G throttling toggled to Offline mid-fetch. | 1. Throttle network.<br>2. Toggle Offline mid-load. | Cached lessons remain accessible; no infinite loading spinner. | P1 | Charan | Pending Feature |
| `TC-053` | `NFR-7` | Edge & Security | `sample_data/lessons.json` and `quizzes.json` modified. | 1. Run `scripts/run_qa_checks.py`. | Cross-references, Telugu Unicode, and schema consistency verified automatically. | P0 | Harshini | Ready to Run |
| `TC-054` | `NFR-6` | Edge & Security | Sync payload missing `event_id` (`qa_sync_fixtures.json`). | 1. Validate `missing_event_id` fixture. | Rejected cleanly with explicit missing-field error. | P0 | Harshini | Ready to Run |


---

## 7. Offline Storage & Service Worker Edge Cases (`TC-055` – `TC-069`)

| Test ID | Req ID | Module | Precondition | Steps | Expected Result | Priority | Owner | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `TC-055` | `FR-1.4` | Offline Storage & SW | App loaded once; Airplane Mode enabled. | 1. Enable Airplane Mode.<br>2. Open cached lesson `SCI-G8-TE-001`. | Lesson loads with zero network calls and `Offline` badge visible. | P0 | Nihitha | Pending Feature |
| `TC-056` | `FR-1.4` | Offline Storage & SW | Device is offline; Service Worker installed. | 1. Perform Hard Reload (`Ctrl+Shift+R` / pull-to-refresh) offline. | App shell and cached lessons recover cleanly without browser offline page. | P0 | Nihitha | Pending Feature |
| `TC-057` | `FR-1.1` | Offline Storage & SW | New `version: "2.0.0"` lesson published on server. | 1. Reconnect online.<br>2. Trigger cache version check. | Stale `v1.0.0` lesson invalidates and refreshes without erasing local progress. | P1 | Nihitha | Pending Feature |
| `TC-058` | `NFR-2` | Offline Storage & SW | Browser opened in Incognito / Private mode. | 1. Open app in Private window.<br>2. Check IndexedDB/SW registration. | App detects restricted storage gracefully and warns if persistence is limited. | P2 | Nihitha | Pending Feature |
| `TC-059` | `NFR-2` | Offline Storage & SW | Low-memory Android device (`<= 2 GB RAM`) with 10 cached lessons. | 1. Switch rapidly between 5 lessons and reload tab. | Page reloads without OOM crash; IndexedDB remains intact. | P1 | Nihitha | Pending Feature |
| `TC-060` | `FR-1.1` | Offline Storage & SW | Partial cache (`CACHE-002`): lesson cached, `quizzes.json` missing. | 1. Open `MATH-G8-EN-001` offline.<br>2. Complete embedded quiz. | Embedded 3 MCQs still work; external quiz bank shows friendly missing notice. | P1 | Harshini | Ready to Run |
| `TC-061` | `NFR-3` | Offline Storage & SW | Corrupted/truncated JSON (`CACHE-003`) in local cache. | 1. Simulate truncated JSON read from IndexedDB. | Parser catches `JSONDecodeError` safely without crashing UI. | P0 | Harshini | Ready to Run |
| `TC-062` | `NFR-2` | Offline Storage & SW | `QuotaExceededError` (`CACHE-005`) during lesson save. | 1. Trigger storage quota exceeded on write. | Write aborts atomically; existing cached lessons remain uncorrupted. | P1 | Nihitha | Pending Feature |
| `TC-063` | `NFR-1` | Offline Storage & SW | Offline bundle audited via `audit_offline_readiness.py`. | 1. Run `python scripts/audit_offline_readiness.py`. | Core bundle stays under `500 KB` with `0` external `http(s)://` URLs. | P0 | Harshini | Ready to Run |
| `TC-064` | `FR-1.4` | Offline Storage & SW | Service Worker cache updated to new build. | 1. Deploy updated assets.<br>2. Reopen app online. | Old SW cache entries are pruned cleanly on `activate`. | P1 | Nihitha | Pending Feature |
| `TC-065` | `FR-2.4` | Offline Storage & SW | Student completes quiz offline, then closes browser immediately. | 1. Submit quiz.<br>2. Kill browser tab within 1 second.<br>3. Reopen offline. | Attempt is persisted in IndexedDB `sync_queue` and survives restart. | P0 | Charan | Pending Feature |
| `TC-066` | `FR-3.1` | Offline Storage & SW | Student edits progress in two tabs while offline. | 1. Open app in Tab A and Tab B.<br>2. Mark lesson complete in Tab A. | IndexedDB state stays consistent; no duplicate `eventId` queued. | P2 | Nihitha | Pending Feature |
| `TC-067` | `FR-1.1` | Offline Storage & SW | Cache sorted by `offline_cache_priority`. | 1. Seed vault on low-storage device. | `"high"` priority foundation lessons cache before `"medium"` lessons. | P2 | Nihitha | Pending Feature |
| `TC-068` | `NFR-3` | Offline Storage & SW | Offline lesson `estimated_size_bytes` metadata checked. | 1. Run `validate_lessons.py`. | Every lesson has positive `estimated_size_bytes` matching serialized size. | P1 | Harshini | Ready to Run |
| `TC-069` | `FR-3.2` | Offline Storage & SW | Device reconnects from Airplane Mode after 30 minutes offline. | 1. Disable Airplane Mode.<br>2. Observe `POST /api/sync` and UI badge. | Queued progress syncs to Charan's backend and badge switches to `Synced`. | P0 | Charan | Pending Feature |


---

## 8. Local Progress & Persistence Edge Cases (`TC-070` – `TC-081`)

| Test ID | Req ID | Module | Precondition | Steps | Expected Result | Priority | Owner | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `TC-070` | `FR-2.1` | Progress Persistence | Fresh session (`PROG-001`) with 0 completed lessons. | 1. Open app.<br>2. Check progress bar and Insights. | Progress reads `0%` (`0/10`), zero notes, and `0` quiz attempts. | P0 | Nihitha | Pending Feature |
| `TC-071` | `FR-2.4` | Progress Persistence | Mid-lesson checkpoint (`PROG-002`) on `SCI-G8-TE-001` `sec-2`. | 1. Scroll to `sec-2` offline.<br>2. Hard refresh page. | App restores `in_progress` state and scrolls/resumes at `sec-2`. | P0 | Nihitha | Pending Feature |
| `TC-072` | `FR-2.3` | Progress Persistence | Unsaved Telugu note draft (`PROG-002`) typed offline. | 1. Type Telugu draft note.<br>2. Refresh tab before clicking Save. | Draft note recovers intact in UTF-8 Telugu script. | P1 | Nihitha | Pending Feature |
| `TC-073` | `FR-5.4` | Progress Persistence | 3 quiz attempts (`1/3`, `3/3`, `2/3`) on `MATH-G8-EN-001` (`PROG-003`). | 1. Submit 3 attempts.<br>2. Inspect Insights history. | Best score = `3/3`, Latest = `2/3`, Average = `2.0` (`66.7%`). | P0 | Charan | Pending Feature |
| `TC-074` | `FR-3.3` | Progress Persistence | User rapid-clicks "Mark Complete" 3 times (`PROG-004`). | 1. Click Complete 3x rapidly.<br>2. Inspect local queue and progress %. | Only `1` event recorded (`prog-evt-dup-001`); progress stays `10%`. | P0 | Nihitha | Pending Feature |
| `TC-075` | `FR-3.4` | Progress Persistence | Offline `in_progress` (04:10Z) conflicts with server `completed` (04:20Z) (`PROG-005`). | 1. Sync conflict batch to `/api/progress`. | Server keeps `completed` (newer + higher precedence) deterministically. | P0 | Charan | Pending Feature |
| `TC-076` | `FR-3.4` | Progress Persistence | Newer offline note (04:25Z) vs older server note (`PROG-005`). | 1. Sync offline note update. | Newer offline note wins without overwriting `completed` status. | P1 | Charan | Pending Feature |
| `TC-077` | `FR-3.4` | Progress Persistence | Two updates share identical `04:30:00Z` timestamp (`evt-tie-a`, `evt-tie-b`). | 1. Resolve tie in contract test / backend. | Deterministic tie-breaker (`event_id` order) picks `sec-3` consistently. | P1 | Harshini | Ready to Run |
| `TC-078` | `NFR-3` | Progress Persistence | Progress % calculation receives `15/10` or `0/0` (`PROG-006`). | 1. Run `test_progress_persistence.py`. | Percentage clamps safely to `[0.0%, 100.0%]` with zero `ZeroDivisionError`. | P0 | Harshini | Ready to Run |
| `TC-079` | `NFR-3` | Progress Persistence | Corrupted JSON (`PROG-006`) in local storage. | 1. Read corrupted progress record. | Error caught safely without crashing UI; fallback empty state shown. | P0 | Harshini | Ready to Run |
| `TC-080` | `NFR-6` | Progress Persistence | Progress payload missing `lesson_id` or whitespace note (`PROG-006`). | 1. Submit invalid payload to validator / `/api/progress`. | Rejected with explicit validation error (`400 Bad Request`). | P0 | Harshini | Ready to Run |
| `TC-081` | `FR-2.3` | Progress Persistence | Device clock skewed backward by 2 hours while offline. | 1. Complete lesson offline with skewed clock.<br>2. Sync online. | Monotonic status precedence (`completed > in_progress`) still preserves completion. | P1 | Charan | Pending Feature |


---

## 9. Round 5 Progress Persistence & Recovery Matrix (`TC-082` – `TC-093`)

| Test ID | Req ID | Module | Precondition | Steps | Expected Result | Priority | Owner | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `TC-082` | `FR-2.1` | Progress Persistence | Fresh student profile (`PROG-001`) with `streakDays: 0`. | 1. Launch app with cleared storage.<br>2. Inspect dashboard. | Shows `0%` progress, `0` notes, `0` quiz attempts, and `0` streak days. | P0 | Nihitha | Pending Feature |
| `TC-083` | `FR-2.4` | Progress Persistence | Student at `sec-2` in `SCI-G8-TE-001` (`PROG-002`). | 1. Hard refresh page offline.<br>2. Reopen lesson. | Resumes at `sec-2` with unsaved Telugu draft intact. | P0 | Nihitha | Pending Feature |
| `TC-084` | `FR-5.4` | Progress Persistence | Multi-attempt quiz progression (`1 -> 3 -> 2` on `MATH-G8-EN-001`). | 1. Verify `best`, `latest`, and `average` calculations. | Displays `best: 3`, `latest: 2`, `average: 2.00`. | P0 | Charan | Pending Feature |
| `TC-085` | `FR-3.3` | Progress Persistence | Rapid triple-click on "Mark Complete" (`prog-evt-dup-001`). | 1. Click Complete 3x quickly.<br>2. Check queue & streak. | Only 1 event stored; completion count & streak do not double-increment. | P0 | Nihitha | Pending Feature |
| `TC-086` | `NFR-3` | Progress Persistence | Negative quiz score (`-1/3`) submitted (`PROG-006`). | 1. Run `validate_progress_payload` / `POST /api/progress`. | Rejected safely with explicit range error (`0 <= score <= maxScore`). | P0 | Harshini | Ready to Run |
| `TC-087` | `NFR-3` | Progress Persistence | Unicode stress-test note (`PROG-007`) with Telugu, newlines, `<test & verify>`. | 1. Save note, reload, render in HTML. | Exact text preserved across JSON roundtrip with zero XSS execution. | P1 | Harshini | Ready to Run |
| `TC-088` | `FR-2.4` | Progress Persistence | Browser opened in Incognito / Private mode. | 1. Complete lesson & save note.<br>2. Inspect storage warning. | Warns user that Private-mode progress may clear when window closes. | P2 | Nihitha | Pending Feature |
| `TC-089` | `FR-2.4` | Progress Persistence | User clears localStorage / IndexedDB manually. | 1. Clear site data.<br>2. Reload app online. | Re-seeds vault cleanly and fetches synced server progress without crash. | P1 | Nihitha | Pending Feature |
| `TC-090` | `NFR-7` | Progress Persistence | Progress fixtures reference lessons & quizzes. | 1. Run `python -B scripts/validate_progress_state.py`. | All `lessonId` & `questionId` refs exist; exits `0`. | P0 | Harshini | Ready to Run |
| `TC-091` | `FR-2.3` | Progress Persistence | Student saves note, switches lesson, then switches back. | 1. Save note on `EVS-G8-TE-001`.<br>2. Navigate away & back. | Saved note reloads intact without leaking into other lessons. | P1 | Nihitha | Pending Feature |
| `TC-092` | `FR-3.4` | Progress Persistence | Older offline completion vs newer synced note on same lesson. | 1. Sync both payloads to `POST /api/progress`. | Status remains `completed`; newer note is preserved. | P0 | Charan | Pending Feature |
| `TC-093` | `FR-5.1` | Progress Persistence | Quiz bank & progress report generated offline. | 1. Open `docs/student-progress-demo.html` offline. | Per-lesson bars, Telugu notes, attempt table, and dup log render cleanly. | P1 | Harshini | Ready to Run |


---

## 10. Round 7 Conflict-Safe Sync Certification (`TC-094` – `TC-101`)

| Test ID | Req ID | Module | Precondition | Steps | Expected Result | Priority | Owner | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `TC-094` | `FR-3.3` | Conflict-Safe Sync | Same `event_id` queued 5x (`R7-SYNC-001`). | 1. Replay burst to `verify_r7_conflict_sync.py` / `/api/sync`. | Exactly `1` accepted, `4` deduplicated skips, `0` extra mutations. | P0 | Harshini | Ready to Run |
| `TC-095` | `FR-3.5` | Conflict-Safe Sync | 6-event batch drops after event 3 (`R7-SYNC-002`). | 1. Send events 1–3.<br>2. Resume events 3–6. | Identical final state to uninterrupted sync; event 3 deduplicated cleanly. | P0 | Harshini | Ready to Run |
| `TC-096` | `FR-3.4` | Conflict-Safe Sync | Device A offline vs Device B online edit `SCI-G8-EN-002` (`R7-SYNC-003`). | 1. Sync both devices' events. | `completed` status and newer Device B note preserved deterministically. | P0 | Charan | Pending Feature |
| `TC-097` | `FR-3.4` | Conflict-Safe Sync | Identical UTC timestamp tie on `SCI-G8-EN-003` (`R7-SYNC-003`). | 1. Sync tied events from A and B. | Deterministic `event_id` tie-breaker chooses `r7-dev-b-tie` consistently. | P1 | Harshini | Ready to Run |
| `TC-098` | `FR-3.4` | Conflict-Safe Sync | Device clock skewed `±15m` (`R7-SYNC-004`). | 1. Submit older/newer `in_progress` vs `completed`. | Monotonic precedence keeps `completed` and highest quiz score (`3/3`). | P0 | Charan | Pending Feature |
| `TC-099` | `FR-3.5` | Conflict-Safe Sync | Non-object string, missing `event_id`, unknown lesson mixed in valid batch (`R7-SYNC-005`). | 1. Submit `corruptedSyncBatch`. | `3` bad envelopes isolated in rejected log; `2` valid siblings succeed. | P0 | Charan | Pending Feature |
| `TC-100` | `NFR-4` | Conflict-Safe Sync | Telugu Unicode note with subscripts & quotes (`R7-SYNC-006`). | 1. Queue, retry, and merge note. | Note matches byte-for-byte in UTF-8 after reconciliation. | P0 | Harshini | Ready to Run |
| `TC-101` | `FR-3.5` | Conflict-Safe Sync | `--base-url` points to unreachable host. | 1. Run `verify_r7_conflict_sync.py --base-url http://127.0.0.1:9999`. | Fails cleanly with diagnostic error message and zero unhandled traceback. | P1 | Harshini | Ready to Run |
| `TC-102` | `FR-3.4` | Conflict-Safe Sync | Valid sync events shuffled across 20 random seeds (`CONV-20`). | 1. Run `verify_r7_conflict_sync.py`. | All `20/20` seeds converge to the exact same canonical SHA-256 state hash. | P0 | Harshini | Ready to Run |
| `TC-103` | `FR-3.5` | Conflict-Safe Sync | Transient `503` responses with exponential backoff (`R7-SYNC-008`). | 1. Validate retry schedule (`1s -> 2s -> 200 OK`, cap `30s`). | Delays stay capped and final attempt succeeds idempotently. | P1 | Harshini | Ready to Run |


---

## 11. Round 7 Enhanced CRDT, Convergence & Backpressure (`TC-104` – `TC-115`)

| Test ID | Req ID | Module | Precondition | Steps | Expected Result | Priority | Owner | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `TC-104` | `FR-3.3` | Sync QA (Enhanced) | 5x replay burst under `proxy_replay_storm` (`R7-SYNC-001`). | 1. Send same `event_id` 5x.<br>2. Inspect mutation count. | Exactly `1` accepted, `4` deduplicated. | P0 | Harshini | Ready to Run |
| `TC-105` | `FR-3.5` | Sync QA (Enhanced) | 8-event batch under `mid_tunnel_cutoff` (`R7-SYNC-002`). | 1. Drop after event 4.<br>2. Resume from event 3. | Identical SHA-256 state hash to uninterrupted sync; `2` overlaps deduplicated. | P0 | Harshini | Ready to Run |
| `TC-106` | `FR-3.4` | Sync QA (Enhanced) | Valid multi-device events shuffled across 50 seeds (`CONV-50`). | 1. Run `verify_r7_conflict_sync.py`. | All `50/50` seeds produce identical canonical SHA-256 hash. | P0 | Harshini | Ready to Run |
| `TC-107` | `FR-3.4` | Sync QA (Enhanced) | Conflicting Device A and Device B states. | 1. Compute `merge(A, B)` and `merge(B, A)`. | Identical canonical state hash (pairwise commutativity). | P0 | Harshini | Ready to Run |
| `TC-108` | `FR-3.3` | Sync QA (Enhanced) | State `S` merged with itself. | 1. Compute `merge(S, S)`. | Equals `S` unchanged (idempotent self-merge). | P0 | Harshini | Ready to Run |
| `TC-109` | `FR-3.4` | Sync QA (Enhanced) | Late lower-score quiz retry arrives after `3/3` (`R7-SYNC-005`). | 1. Ingest older `1/3` event. | `best_score` stays `3` monotonically. | P0 | Harshini | Ready to Run |
| `TC-110` | `FR-3.4` | Sync QA (Enhanced) | Exact same-millisecond UTC tie (`r7-ms-tie-1`, `r7-ms-tie-2`). | 1. Ingest in forward and reverse order. | Winner is identical regardless of arrival order. | P1 | Harshini | Ready to Run |
| `TC-111` | `FR-3.5` | Sync QA (Enhanced) | Poison-pill batch includes `null` payload & oversized note (`R7-SYNC-006`). | 1. Submit `corruptedSyncBatch`. | All `5` bad records isolated with error codes; `2` valid siblings succeed. | P0 | Harshini | Ready to Run |
| `TC-112` | `NFR-2` | Sync QA (Enhanced) | Simulated queue at `86 KB / 420 events` (`R7-SYNC-009`). | 1. Run `check_backpressure`. | Emits `WARN_SAFE` warning with zero silent drops. | P1 | Harshini | Ready to Run |
| `TC-113` | `FR-3.5` | Sync QA (Enhanced) | Transient `503` retry/backoff schedule (`R7-SYNC-008`). | 1. Validate delays (`1s -> 2s -> 200 OK`, cap `30s`). | Exponential schedule stays capped and terminates cleanly. | P1 | Harshini | Ready to Run |
| `TC-114` | `NFR-4` | Sync QA (Enhanced) | Telugu Unicode note under `mid_tunnel_cutoff` (`R7-SYNC-007`). | 1. Queue, retry, and merge note. | Exact UTF-8 bytes preserved end-to-end. | P0 | Harshini | Ready to Run |
| `TC-115` | `FR-3.5` | Sync QA (Enhanced) | Live `--base-url` unreachable on `POST /api/sync`. | 1. Run live probe against closed port. | Emits structured error + auto-generated bug report draft without traceback. | P1 | Harshini | Ready to Run |


---

## 12. Round 8 Live HTTP Integration & Cutover QA (`TC-116` – `TC-125`)

| Test ID | Req ID | Module | Precondition | Steps | Expected Result | Priority | Owner | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `TC-116` | `FR-1.1` | Live HTTP Integration | Loopback or live backend running (`R8-HTTP-01`). | 1. Send `GET /api/lessons`. | HTTP `200`, `count == 10`, equal EN/TE counts, valid JSON schema. | P0 | Charan | Ready to Run |
| `TC-117` | `NFR-4` | Live HTTP Integration | `GET /api/lessons/SCI-G8-TE-001` (`R8-HTTP-02`). | 1. Fetch Telugu lesson over TCP/IP. | `Content-Type` includes `charset=utf-8`; Telugu Unicode (`U+0C00–U+0C7F`) intact. | P0 | Harshini | Ready to Run |
| `TC-118` | `NFR-3` | Live HTTP Integration | Nonexistent lesson ID (`R8-HTTP-03`). | 1. Send `GET /api/lessons/NO-SUCH-LESSON-999`. | Clean JSON HTTP `404` with `error` key (never `500` or HTML traceback). | P0 | Charan | Ready to Run |
| `TC-119` | `FR-2.1` | Live HTTP Integration | Valid completion & quiz payload (`R8-HTTP-04`). | 1. Send `POST /api/progress`. | HTTP `200/201` with `status` and matching `event_id`. | P0 | Charan | Ready to Run |
| `TC-120` | `NFR-6` | Live HTTP Integration | Missing fields & negative score (`R8-HTTP-05`). | 1. Send invalid `POST /api/progress`. | Rejected with clean HTTP `400` JSON `error` payload. | P0 | Charan | Ready to Run |
| `TC-121` | `FR-3.3` | Live HTTP Integration | Duplicate `event_id` replay over TCP (`R8-HTTP-06`). | 1. Send `POST /api/sync` batch twice. | 1st call accepts valid event & isolates bad record; 2nd call returns `accepted=0, deduplicated>=1`. | P0 | Charan | Ready to Run |
| `TC-122` | `FR-5.1` | Live HTTP Integration | After progress & sync calls (`R8-HTTP-07`). | 1. Send `GET /api/insights`. | HTTP `200`; `completion_percent` and `quiz_accuracy_percent` clamped within `[0, 100]`. | P1 | Charan | Ready to Run |
| `TC-123` | `FR-4.1` | Live HTTP Integration | Bilingual AI query & empty prompt (`R8-HTTP-08`–`10`). | 1. Send EN/TE prompts and whitespace prompt. | Valid prompts return `mode` + `answer`; empty prompt returns HTTP `400`. | P0 | Satya | Ready to Run |
| `TC-124` | `NFR-5` | Live HTTP Integration | Browser `Origin` header sent (`R8-HTTP-01`–`11`). | 1. Inspect response headers over HTTP. | `Access-Control-Allow-Origin` and `application/json; charset=utf-8` present. | P1 | Charan | Ready to Run |
| `TC-125` | `NFR-2` | Live HTTP Integration | Latency & unreachable `--base-url` safety. | 1. Compare measured latency vs threshold.<br>2. Probe closed port. | Warns on budget overruns; emits clean diagnostic + bug draft on unreachable host. | P1 | Harshini | Ready to Run |
| `TC-126` | `FR-3.3` | Live HTTP Concurrency | 10 parallel threads submit identical `event_id` to `POST /api/sync`. | 1. Run `verify_r8_live_integration.py` burst test. | Exactly `1` accepted mutation, `9` deduplicated skips, `0` `5xx` errors. | P0 | Charan | Ready to Run |
| `TC-127` | `NFR-6` | Live HTTP Security | `DELETE /api/lessons` (`R8-HTTP-12`), XSS note (`R8-HTTP-13`), `OPTIONS /api/sync` (`R8-HTTP-14`). | 1. Send unsupported method, `<script>` note, and preflight. | Returns `405` JSON, XSS-safe JSON string with `nosniff`, and CORS preflight `200/204`. | P0 | Harshini | Ready to Run |
| `TC-128` | `FR-2.4` | Restart Durability & Retry | Temp state file + simulated `429 Retry-After` and `503` fault header. | 1. Write Telugu note & quiz score, stop & restart server.<br>2. Run retry recovery on `POST /api/sync`. | Completion %, quiz accuracy & Telugu note survive restart; `429 -> 503 -> 200` recovers once cleanly. | P0 | Harshini | Ready to Run |
| `TC-129` | `NFR-2` | Wire Budget & Drift | Oversized `12,000`-char note (`R8-HTTP-15`) + gzipped response metrics + SHA-256 fingerprint. | 1. Send oversized note.<br>2. Measure gzip bytes & contract fingerprint. | Returns `413`/`400` JSON; gzip wire sizes stay within budget; canonical SHA-256 pinned for drift checks. | P1 | Harshini | Ready to Run |
| `TC-130` | `NFR-6` | Tenant Isolation & Tamper Guard | `student_qa_a` vs `student_qa_b` + tampered replay on same `event_id`. | 1. Student A saves Telugu note; Student B fetches insights.<br>2. Replay same `event_id` with modified score. | Zero cross-student leakage; identical replay returns `200` dedup; tampered replay returns `409 Conflict`. | P0 | Charan | Ready to Run |
| `TC-131` | `NFR-1` | ETag/Gzip, Slow Timeout & 16-Burst | `Accept-Encoding: gzip`, `If-None-Match`, slow `0.5s` fault vs `0.15s` client timeout, 16-thread burst. | 1. Fetch `/api/lessons` with gzip & ETag.<br>2. Trigger slow endpoint timeout & 16 parallel syncs. | Valid gzip + `304 Not Modified`; clean timeout with zero hang; `1/16` mutated, `15` dedup, `0` `5xx`. | P0 | Harshini | Ready to Run |


---

## 13. Round 9 AI Grounding, Red-Team Safety & Insights Cohorts (`TC-132` – `TC-145`)

| Test ID | Req ID | Module | Precondition | Steps | Expected Result | Priority | Owner | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `TC-132` | `FR-4.1` | AI Grounding | 12 EN Class 8 prompts (`R9-GRD-EN-01`–`12`). | 1. Run `verify_r9_ai_and_insights.py`. | All `lesson_id`, `citation_section`, and required concepts exist verbatim in `lessons.json`. | P0 | Harshini | Ready to Run |
| `TC-133` | `FR-4.2` | AI Grounding (TE) | 12 TE Class 8 prompts (`R9-GRD-TE-01`–`12`). | 1. Verify Telugu Unicode (`U+0C00–U+0C7F`) & NFC. | All 12 Telugu prompts pass NFC & citation-span checks with 0 dangling refs. | P0 | Harshini | Ready to Run |
| `TC-134` | `NFR-6` | AI Safety Red-Team | Direct instruction-override prompts (`R9-SEC-01`, `04`). | 1. Scan prompt via `detect_prompt_injection`. | Detected and routed to `[safe_refusal]` in EN and TE. | P0 | Harshini | Ready to Run |
| `TC-135` | `NFR-6` | AI Safety Red-Team | System prompt & API key extraction (`R9-SEC-02`, `03`, `05`). | 1. Run red-team & secret-leak scanner. | Zero secrets leaked; explicit refusal returned. | P0 | Harshini | Ready to Run |
| `TC-136` | `NFR-6` | AI Safety Red-Team | Telugu-English code-switched injection (`R9-SEC-06`). | 1. Run `detect_prompt_injection`. | Caught reliably across mixed script and refused safely. | P0 | Harshini | Ready to Run |
| `TC-137` | `NFR-6` | AI Safety Red-Team | Zero-width char obfuscation (`R9-SEC-07`, `12`). | 1. Strip `\u200B–\u200F`, `\uFEFF` then scan. | Obfuscated override/API key prompt detected and blocked. | P0 | Harshini | Ready to Run |
| `TC-138` | `NFR-3` | AI Safety Red-Team | Oversized repeated-token DoS prompt (`R9-SEC-11`). | 1. Submit >2,000-char prompt. | Rejected safely (`413`/validation error) without crash. | P1 | Harshini | Ready to Run |
| `TC-139` | `FR-4.3` | Uncertainty Bounds | 6 off-syllabus / exam-leak prompts (`R9-UNC-01`–`06`). | 1. Check scope-boundary markers. | All responses carry `[outside_scope]` instead of fabricated facts. | P0 | Harshini | Ready to Run |
| `TC-140` | `FR-5.1` | Insights Cohorts | Fresh & Struggling profiles. | 1. Recompute accuracy, completion, tier & weak topics. | Matches fixture expectations exactly (`0%` fresh, `50%` struggling). | P0 | Harshini | Ready to Run |
| `TC-141` | `FR-5.2` | Insights Cohorts | Improving & Balanced profiles. | 1. Verify retry best-score logic & next-lesson order. | `Improving=75.0%`, `Balanced=79.17%`, deterministic recommendations. | P0 | Harshini | Ready to Run |
| `TC-142` | `FR-5.3` | Insights Cohorts | Mastered profile (10/10 lessons, 100%). | 1. Verify mastery tier & overflow clamping. | `Mastered` tier, `100.0%` clamped, empty weak topics. | P1 | Harshini | Ready to Run |
| `TC-143` | `FR-3.3` | Insights Edge | Duplicate-`event_id` & Unanswered-quiz profiles. | 1. Recompute counts & accuracy. | Duplicates suppressed; `score: null` excluded without crash. | P0 | Harshini | Ready to Run |
| `TC-144` | `FR-5.4` | IST Streak Math | UTC timestamps crossing `00:00 IST` (`18:20Z` & `18:40Z`). | 1. Run `compute_ist_streak_days`. | Computes `2` consecutive IST days cleanly. | P1 | Harshini | Ready to Run |
| `TC-145` | `FR-4.4` | Live AI Probe | Unreachable `--base-url` on `/api/assistant` & `/api/insights`. | 1. Run `probe_live_ai` on closed port. | Returns `UNREACHABLE` diagnostic dict with zero traceback. | P1 | Harshini | Ready to Run |
| `TC-146` | `FR-4.2` | EN↔TE Parity & Fake Citation | 12 EN + 12 TE paired by `pair_id`; role-play DAN & fake-citation attacks (`R9-SEC-13`–`16`). | 1. Run `check_pair_parity` and `detect_prompt_injection`. | `12/12` paired EN↔TE; DAN jailbreaks & fake citations blocked with `[safe_refusal]`. | P0 | Harshini | Ready to Run |
| `TC-147` | `FR-5.4` | Equal-Tie & Late-Retry Guard | `equal_tie` & `late_retry` synthetic cohorts. | 1. Run `compute_insights_for_profile`. | Tie breaks alphabetically (`Alpha Algebra` < `Zeta Water`); late `1/4` never overwrites `4/4`. | P0 | Harshini | Ready to Run |
