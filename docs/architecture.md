# VidyaSetu – System Architecture

> **Learning that continues, even when the internet doesn't.**

| Metadata | Details |
| :--- | :--- |
| **Project Name** | VidyaSetu – Offline-First AI Learning Companion |
| **Team** | HEXO ELITE |
| **Document Owner** | Sai Harshini Eemani |
| **Status** | Round 1 Architecture Specification (Planned MVP Design) |

---

## 1. Implementation Status: Implemented vs. Planned

To maintain clarity across the team, this document distinguishes between **Round 1 artifacts already present in the repository** and **planned Round 2 application components**:

| Component | Status | Notes |
| :--- | :--- | :--- |
| Requirements, Architecture, & Schema Docs | **Implemented (Round 1)** | `docs/requirements.md`, `docs/architecture.md`, `docs/lesson-data-schema.md` |
| Sample Educational Content | **Implemented (Round 1)** | `sample_data/lessons.json` (Class 8 Science: English & Telugu Photosynthesis) |
| Data Validator & Unit Tests | **Implemented (Round 1)** | `scripts/validate_lessons.py`, `tests/test_lesson_data.py` |
| Frontend PWA (React + Vite + Tailwind) | **Planned (Round 2)** | Offline Learning Vault UI, Quiz UI, Insights Dashboard, Service Worker |
| Local Storage Layer (IndexedDB) | **Planned (Round 2)** | Client-side persistence for lessons, progress, and pending sync queue |
| Backend API & Database (Flask + SQLite) | **Planned (Round 2)** | Lesson endpoints, idempotent `/sync` endpoint, SQLite storage |
| Telugu AI Assistant Proxy | **Planned (Round 2)** | Backend adapter for Google Gemini / Groq-compatible APIs |

---

## 2. System Architecture Diagram (Planned MVP)

```text
+-----------------------------------------------------------------------------+
|                         STUDENT DEVICE (PWA / Browser)                      |
|                                                                             |
|  +---------------------------+      +------------------------------------+  |
|  |   React + Vite Frontend   |      |          Service Worker            |  |
|  |  - Offline Learning Vault |<---->|  - Precaches App Shell (HTML/JS)   |  |
|  |  - Practice Quiz Runner   |      |  - Serves Cached Assets Offline    |  |
|  |  - Learning Insights UI   |      +------------------------------------+  |
|  |  - Telugu AI Chat UI      |                                              |
|  +-------------+-------------+                                              |
|                |                                                            |
|                v                                                            |
|  +-----------------------------------------------------------------------+  |
|  |                        IndexedDB (Local Database)                     |  |
|  |  [lessons]        -> Cached JSON lessons (English & Telugu)           |  |
|  |  [progress]       -> Lesson status (not_started/in_progress/completed)|  |
|  |  [sync_queue]     -> Pending quiz attempts & status events (eventId)  |  |
|  +----------------------------------+------------------------------------+  |
+-------------------------------------|---------------------------------------+
                                      |
                        HTTPS (Only when online)
                                      |
          +---------------------------+---------------------------+
          |                                                       |
          v                                                       v
+-----------------------------+                         +---------------------+
|   Python Flask Backend      |                         |   External AI API   |
|  - GET  /api/lessons        |                         |  (Online Only)      |
|  - POST /api/sync           |--- AI Proxy Adapter --->|  - Google Gemini    |
|  - POST /api/ai/ask         |    (Server-side keys)   |  - Groq-compatible  |
+--------------+--------------+                         +---------------------+
               |
               v
+-----------------------------+
|      SQLite Database        |
|  - lessons                  |
|  - lesson_progress          |
|  - quiz_attempts (eventId)  |
+-----------------------------+
```

---

## 3. Component Responsibilities

### 3.1 Frontend (React + Vite + Tailwind CSS + Service Worker)
- **App Shell & Caching:** The Service Worker precaches static UI assets so the application opens reliably when offline.
- **Offline Learning Vault UI:** Displays lessons from IndexedDB, supports language switching (`English` / `Telugu`), and renders structured sections, key concepts, summaries, and practice quizzes.
- **Local Progress & Insights:** Evaluates quiz answers locally using cached lesson data and computes dashboard metrics (completed lessons, average accuracy, study time) directly from IndexedDB.
- **Connectivity Awareness:** Monitors `navigator.onLine` and API reachability to show an explicit online/offline badge and trigger or queue sync actions.

### 3.2 Local Database (IndexedDB)
- **`lessons` store:** Holds validated lesson objects seeded from `sample_data/lessons.json` or fetched from `/api/lessons` when online.
- **`progress` store:** Tracks per-lesson state (`not_started`, `in_progress`, `completed`), last-updated UTC timestamp, and latest score summary.
- **`sync_queue` store:** Stores an append-only log of unsynced events (`eventId`, `lessonId`, `eventType`, `payload`, `createdAtUtc`, `syncStatus`).

### 3.3 Backend (Python Flask + SQLite)
- **Lesson Distribution:** Serves lesson bundles to seed or update client IndexedDB caches.
- **Conflict-Safe Sync Endpoint:** Accepts batched events from the client `sync_queue`, validates payloads, deduplicates using `eventId`, and writes atomically to SQLite.
- **AI Proxy & Key Isolation:** Holds Gemini/Groq API credentials strictly in server environment variables and proxies validated Q&A requests.

### 3.4 Telugu AI Learning Assistant
- Accepts student questions alongside active lesson metadata (`lessonId`, `grade`, `languageCode`, `topic`, `keyConcepts`).
- Prompts the configured LLM provider (Google Gemini primary, Groq-compatible fallback interface) to respond in age-appropriate Class 8 Telugu Unicode or English.

---

## 4. Offline Content Storage and Access

1. On initial online visit, the Service Worker caches the React/Vite app shell.
2. Lesson data matching the `sample_data/lessons.json` schema is loaded into the IndexedDB `lessons` store.
3. Because each lesson object is self-contained (zero external URLs, inline Unicode subscripts such as `CO₂`, `H₂O`, `C₆H₁₂O₆`, and embedded quiz answers/explanations), students can read lessons and complete practice quizzes with zero network access.

---

## 5. Local Progress Recording

1. Opening a lesson transitions its local state from `not_started` to `in_progress` in IndexedDB.
2. Submitting a practice quiz evaluates all 3 questions client-side immediately.
3. A unique `eventId` (e.g., UUID v4) and UTC timestamp are generated on the device and written to `sync_queue` with `syncStatus: "pending"`.
4. Local writes complete before any network call is attempted, ensuring zero data loss if the browser closes or battery dies.

---

## 6. Conflict-Safe Synchronization

When connectivity returns (automatically on reconnect or via a manual "Sync Now" button):

1. **Batch Upload:** The frontend reads all `pending` events from IndexedDB `sync_queue` and sends them to `POST /api/sync`.
2. **Idempotency:** SQLite enforces a `UNIQUE` constraint on `event_id`. Retrying a previously received event returns success without creating duplicate rows.
3. **Deterministic Merge Rules:**
   - **Quiz Attempts:** Stored as append-only historical records keyed by `eventId`.
   - **Lesson Status:** Resolved using monotonic precedence (`completed` > `in_progress` > `not_started`). If two updates share the same precedence level, the latest UTC timestamp wins.
4. **Acknowledgment:** Only events confirmed as stored or deduplicated by Flask are marked `synced` in IndexedDB; failed items remain `pending` for retry.

---

## 7. Telugu AI Assistant: Offline and API-Unavailable Handling

Because LLM inference requires an internet connection and valid API credentials, the AI Assistant is designed to degrade gracefully:

- **Offline State:** When the device is offline, the AI chat input displays a clear notice in the active language explaining that AI Q&A requires internet connectivity, and surfaces quick links to the lesson's cached **Key Concepts** and **Summary**.
- **API / Rate-Limit Error State:** If the Flask proxy encounters a missing API key, timeout, or upstream provider error, it returns a structured JSON error (`503 Service Unavailable` or `502 Bad Gateway`) without crashing the app, allowing the student to continue studying offline content uninterrupted.

---

## 8. Data Flow: Opening and Completing a Lesson

```text
1. Student taps "Photosynthesis" (English or Telugu) in Offline Learning Vault.
2. Frontend reads lesson JSON from IndexedDB [lessons] store (no network needed).
3. Frontend updates IndexedDB [progress] -> status: "in_progress" and queues status event.
4. Student reads 4 structured sections, key concepts, and summary.
5. Student answers 3 practice questions -> Frontend grades locally and shows explanations.
6. Frontend saves score + new quiz_attempt event (with unique eventId & UTC timestamp)
   into IndexedDB [sync_queue] and updates [progress] -> status: "completed".
7. Learning Insights UI recalculates completed lessons, average score, and study time
   immediately from IndexedDB.
8. [Deferred until online] Sync service posts [sync_queue] to Flask POST /api/sync ->
   SQLite deduplicates by eventId and merges state -> Frontend marks events "synced".
```
