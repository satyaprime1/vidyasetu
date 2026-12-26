# VidyaSetu – QA Test Case Matrix (42 Test Cases)

| Metadata | Details |
| :--- | :--- |
| **Project** | VidyaSetu – Offline-First AI Learning Companion |
| **QA Owner** | Sai Harshini Eemani |
| **Scope** | End-to-End MVP QA Matrix (6 Core Modules) |
| **Total Test Cases** | 42 (`TC-001` through `TC-042`) |
| **Status Legend** | `Pending Feature` = Awaiting Frontend/Backend integration on branch |

---

## 1. Offline Learning Vault (`TC-001` – `TC-007`)

| Test ID | Module | Precondition | Steps | Expected Result | Priority | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `TC-001` | Offline Learning Vault | App loaded online once; Service Worker active. | 1. Open Offline Learning Vault.<br>2. Verify lessons from `sample_data/lessons.json` appear.<br>3. Turn on Airplane Mode / DevTools Offline. | All 10 cached lessons remain visible in the vault list with zero network errors. | P0 | Pending Feature |
| `TC-002` | Offline Learning Vault | Device is offline; app is closed. | 1. Reopen the PWA URL while offline.<br>2. Wait for app shell to load. | App shell loads from Service Worker cache without browser "No Internet" error page. | P0 | Pending Feature |
| `TC-003` | Offline Learning Vault | Device is offline; English lesson `SCI-G8-EN-001` is cached. | 1. Open `SCI-G8-EN-001`.<br>2. Scroll through all 4 sections, key concepts, examples, and summary. | All text, chemical subscripts (`CO₂`, `H₂O`), and illustrative notice render completely offline. | P0 | Pending Feature |
| `TC-004` | Offline Learning Vault | Device is offline; Telugu lesson `SCI-G8-TE-001` is cached. | 1. Switch language filter to Telugu.<br>2. Open `SCI-G8-TE-001`. | All Telugu Unicode sections, terms, and summary render legibly without missing glyphs or tofu boxes. | P0 | Pending Feature |
| `TC-005` | Offline Learning Vault | Vault contains Science, Math, and EVS lessons. | 1. Filter by Subject = `Mathematics`.<br>2. Filter by Language = `Telugu`. | Only `MATH-G8-TE-001` displays; switching filters works instantaneously offline. | P1 | Pending Feature |
| `TC-006` | Offline Learning Vault | Paired lessons share `translationGroupId`. | 1. Open `SCI-G8-EN-002`.<br>2. Tap "Switch to Telugu". | App navigates directly to `SCI-G8-TE-002` offline without losing lesson context. | P1 | Pending Feature |
| `TC-007` | Offline Learning Vault | User is online with an older `schemaVersion` in IndexedDB. | 1. Serve updated lesson bundle with newer `schemaVersion`.<br>2. Reload app online. | IndexedDB refreshes lesson store cleanly without corrupting existing local progress. | P2 | Pending Feature |

---

## 2. Local Progress Engine (`TC-008` – `TC-014`)

| Test ID | Module | Precondition | Steps | Expected Result | Priority | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `TC-008` | Local Progress Engine | Device is offline; lesson `SCI-G8-EN-001` is `not_started`. | 1. Open `SCI-G8-EN-001`.<br>2. Inspect local progress state. | Status immediately transitions to `in_progress` in IndexedDB before any network call. | P0 | Pending Feature |
| `TC-009` | Local Progress Engine | Device is offline; student is on `SCI-G8-EN-001`. | 1. Tap "Mark Lesson Complete".<br>2. Hard refresh the browser while still offline. | Status remains `completed` after reload. | P0 | Pending Feature |
| `TC-010` | Local Progress Engine | Device is offline; student opens lesson quiz. | 1. Answer all 3 MCQs (2 correct, 1 wrong).<br>2. Submit quiz. | Client grades answers locally, displays score (`2/3`), and shows explanations for all items. | P0 | Pending Feature |
| `TC-011` | Local Progress Engine | Quiz submitted offline. | 1. Close browser tab completely.<br>2. Reopen app offline.<br>3. Open Insights/History. | Quiz attempt, score, and UTC timestamp persist intact in IndexedDB. | P0 | Pending Feature |
| `TC-012` | Local Progress Engine | Device is offline; student writes study notes on a lesson. | 1. Save a Telugu/English note on `MATH-G8-TE-001`.<br>2. Reload page offline. | Saved note reloads intact with UTF-8 Telugu characters preserved. | P1 | Pending Feature |
| `TC-013` | Local Progress Engine | Student retakes the same lesson quiz offline. | 1. Complete quiz with `1/3`.<br>2. Retake quiz and score `3/3`. | Both attempts are stored as separate append-only records with unique `eventId`s. | P1 | Pending Feature |
| `TC-014` | Local Progress Engine | Student opens `quizzes.json` practice bank filtered by `challenging`. | 1. Select `challenging` difficulty for `EVS-G8-EN-001`.<br>2. Submit answer. | Correctness and explanation evaluate locally using cached `quizzes.json`. | P2 | Pending Feature |

---

## 3. Conflict-Safe Synchronization (`TC-015` – `TC-021`)

| Test ID | Module | Precondition | Steps | Expected Result | Priority | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `TC-015` | Conflict-Safe Sync | 3 quiz attempts queued in IndexedDB while offline. | 1. Reconnect to internet.<br>2. Click "Sync Now" (or wait for auto-sync). | All 3 events are sent to Flask `POST /api/sync`, stored in SQLite, and marked `synced` locally. | P0 | Pending Feature |
| `TC-016` | Conflict-Safe Sync | Same sync payload with `eventId = "evt-101"` already synced. | 1. Replay `POST /api/sync` with identical `"evt-101"` payload. | Backend returns success without inserting a duplicate row in SQLite. | P0 | Pending Feature |
| `TC-017` | Conflict-Safe Sync | Server has `completed` (10:05 UTC); offline client sends `in_progress` (10:00 UTC) for same lesson. | 1. Trigger sync.<br>2. Inspect merged status on server and client. | Monotonic precedence preserves `completed` (`completed > in_progress > not_started`). | P0 | Pending Feature |
| `TC-018` | Conflict-Safe Sync | Device reconnects briefly, then drops connection mid-sync. | 1. Start syncing 5 queued events.<br>2. Drop network after 2 events succeed. | First 2 events are marked `synced`; remaining 3 stay `pending` for retry without data loss. | P0 | Pending Feature |
| `TC-019` | Conflict-Safe Sync | Two offline sessions produce events with out-of-order arrival times. | 1. Send older UTC timestamp event after newer UTC timestamp event. | Quiz attempts append cleanly; mutable status uses monotonic precedence + latest UTC timestamp. | P1 | Pending Feature |
| `TC-020` | Conflict-Safe Sync | Client queue has 0 pending events. | 1. Tap "Sync Now" while online. | App completes gracefully with "All progress up to date" and zero unnecessary writes. | P2 | Pending Feature |
| `TC-021` | Conflict-Safe Sync | Server returns HTTP `500` during sync. | 1. Mock/trigger `500` on `/api/sync`.<br>2. Inspect UI and IndexedDB queue. | Pending count remains unchanged; user sees non-blocking retry message. | P1 | Pending Feature |

---

## 4. Telugu & English AI Assistant (`TC-022` – `TC-028`)

| Test ID | Module | Precondition | Steps | Expected Result | Priority | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `TC-022` | AI Assistant | Device is online; `SCI-G8-TE-001` is open. | 1. Ask a Photosynthesis question in Telugu.<br>2. Submit prompt. | Assistant replies in clear, Class 8 Telugu Unicode grounded in lesson concepts. | P0 | Pending Feature |
| `TC-023` | AI Assistant | Device is online; `MATH-G8-EN-001` is open. | 1. Ask "Why is 3x - 5 = 16 solved by adding 5?" in English.<br>2. Submit prompt. | Assistant replies in clear English explaining transposition at Class 8 level. | P0 | Pending Feature |
| `TC-024` | AI Assistant | Device is **offline**; `SCI-G8-EN-002` is open. | 1. Open AI Assistant tab.<br>2. Attempt to send a question. | App shows clear offline notice and links to cached Key Concepts and Summary without crashing. | P0 | Pending Feature |
| `TC-025` | AI Assistant | Device is online; AI API key is missing or rate-limited (`503`). | 1. Submit a question while backend returns `503`. | Friendly fallback message appears; lessons and quizzes remain 100% usable. | P0 | Pending Feature |
| `TC-026` | AI Assistant | Student selects a wrong quiz option and asks AI why. | 1. Submit wrong-answer context to AI Assistant. | Assistant encourages student gently, explains the misconception, and avoids fabricated citations. | P1 | Pending Feature |
| `TC-027` | AI Assistant | Quick-prompt chips are rendered above AI input. | 1. Tap "Explain simply" or "Give a daily-life example" while online. | Prompt populates with active lesson context and returns a concise, relevant reply. | P1 | Pending Feature |
| `TC-028` | AI Assistant | Student asks an off-syllabus university biology question. | 1. Ask an advanced college-level question while in Class 8 lesson. | Assistant notes it is beyond the current lesson scope and avoids inventing textbook facts. | P2 | Pending Feature |

---

## 5. Learning Insights Dashboard (`TC-029` – `TC-035`)

| Test ID | Module | Precondition | Steps | Expected Result | Priority | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `TC-029` | Learning Insights | Device is offline; 2 lessons completed, 1 in progress. | 1. Open Learning Insights Dashboard. | Displays `2` completed lessons and `1` in-progress lesson calculated from IndexedDB. | P0 | Pending Feature |
| `TC-030` | Learning Insights | Student scored `3/3` on Lesson 1 and `1/3` on Lesson 2 offline. | 1. Open Insights Dashboard. | Average accuracy displays `67%` (`4/6`) immediately without server connection. | P0 | Pending Feature |
| `TC-031` | Learning Insights | Student scored `1/3` on `MATH-G8-EN-001`. | 1. Check topic recommendations in Insights. | `Linear Equations` is flagged with a "Review Recommended" indicator. | P1 | Pending Feature |
| `TC-032` | Learning Insights | Completed lessons have `estimatedMinutes` of `15` and `20`. | 1. View total study time metric. | Total estimated study time displays `35 mins` accurately. | P1 | Pending Feature |
| `TC-033` | Learning Insights | 2 events are `pending` sync, 3 are `synced`. | 1. Inspect sync status badge on Insights. | Shows `2 pending updates` and last synced timestamp accurately. | P1 | Pending Feature |
| `TC-034` | Learning Insights | Brand-new user with zero completed lessons/quizzes. | 1. Open Insights Dashboard. | Clean empty state displays (`0` completed, `N/A` or `0%` accuracy) with no `NaN` errors. | P1 | Pending Feature |
| `TC-035` | Learning Insights | Student completes a lesson in Telugu (`SCI-G8-TE-001`). | 1. Open Insights Dashboard in Telugu UI mode. | Topic title and metrics render cleanly in Telugu without layout overflow. | P2 | Pending Feature |

---

## 6. Edge Cases & Security (`TC-036` – `TC-042`)

| Test ID | Module | Precondition | Steps | Expected Result | Priority | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `TC-036` | Edge Cases & Security | AI chat input is empty or whitespace-only. | 1. Tap Send with `""` or `"   "`. | Submission is blocked client-side; no empty request sent to Flask backend. | P1 | Pending Feature |
| `TC-037` | Edge Cases & Security | Backend receives malformed JSON or missing `eventId` on `/api/sync`. | 1. POST `"{bad json"` or `{}` to `/api/sync`. | Flask returns `400 Bad Request` with structured error JSON and leaves SQLite intact. | P0 | Pending Feature |
| `TC-038` | Edge Cases & Security | Student navigates to non-existent `/lessons/INVALID-999`. | 1. Open URL with unknown `lessonId`. | App renders friendly "Lesson not found" state with link back to Vault (no crash). | P1 | Pending Feature |
| `TC-039` | Edge Cases & Security | Network throttled to Slow 3G and toggled offline mid-navigation. | 1. Enable Slow 3G in DevTools.<br>2. Open Vault, then toggle Offline. | Cached lessons remain responsive; no infinite spinner blocks offline reading. | P1 | Pending Feature |
| `TC-040` | Edge Cases & Security | Browser IndexedDB storage quota is simulated full. | 1. Trigger `QuotaExceededError` during local write. | App catches exception gracefully and warns user to free storage instead of silent failure. | P2 | Pending Feature |
| `TC-041` | Edge Cases & Security | Frontend production build is inspected. | 1. Search built JS bundle for `GEMINI_API_KEY` or `GROQ_API_KEY`. | Zero API keys or secrets exist in frontend code or Git history. | P0 | Pending Feature |
| `TC-042` | Edge Cases & Security | Student submits `<script>alert(1)</script>` in AI chat or lesson notes. | 1. Enter HTML/script string and save/render. | Output is escaped as plain text; no script execution occurs (XSS prevented). | P0 | Pending Feature |
