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
