# VidyaSetu – Requirement-to-Test Traceability Matrix

This matrix maps every functional (`FR-*`) and non-functional (`NFR-*`) requirement in [docs/requirements.md](file:///c:/Users/nagac/Downloads/Vidyasetu/docs/requirements.md) to its test cases in [docs/qa-test-matrix.md](file:///c:/Users/nagac/Downloads/Vidyasetu/docs/qa-test-matrix.md) and current validation status.

## 1. Functional Requirements Traceability

| Req ID | Requirement Summary | Mapped Test IDs | Automated Coverage | Current Status |
| :--- | :--- | :--- | :--- | :--- |
| `FR-1.1` | Store lesson packages locally in IndexedDB | `TC-001`, `TC-007` | `validate_lessons.py` (schema) | Pending Feature (Frontend) |
| `FR-1.2` | Browse/filter by grade, subject, topic, language | `TC-005`, `TC-006` | `test_lesson_data.py` | Pending Feature (Frontend) |
| `FR-1.3` | Render sections, concepts, summary, disclaimer, Telugu | `TC-003`, `TC-004` | `test_lesson_data.py` | Pending Feature (Frontend) |
| `FR-1.4` | Cache app shell via Service Worker | `TC-002` | — | Pending Feature (Frontend) |
| `FR-1.5` | Explicit online/offline status indicator | `TC-009` | — | Pending Feature (Frontend) |
| `FR-2.1` | Track lesson status (`not_started`/`in_progress`/`completed`) | `TC-010`, `TC-011` | `test_offline_and_sync_contracts.py` | Pending Feature (Frontend) |
| `FR-2.2` | Grade practice questions offline with explanations | `TC-012`, `TC-016` | `validate_quizzes.py`, `test_quiz_data.py` | Data Ready; UI Pending |
| `FR-2.3` | Persist attempts, notes, timestamps with unique `eventId` | `TC-014`, `TC-015`, `TC-018` | `test_offline_and_sync_contracts.py` | Pending Feature (Frontend) |
| `FR-2.4` | Retain local progress across browser close/restart | `TC-013` | — | Pending Feature (Frontend) |
| `FR-3.1` | Maintain local outbound sync queue | `TC-019` | `qa_sync_fixtures.json` | Pending Feature (Frontend) |
| `FR-3.2` | Trigger sync on reconnect or manual "Sync Now" | `TC-024`, `TC-026` | — | Pending Feature (Frontend) |
| `FR-3.3` | Enforce backend idempotency using unique `eventId` | `TC-020` | `test_offline_and_sync_contracts.py` | Contract Verified; Backend Pending |
| `FR-3.4` | Deterministic conflict merge (monotonic + UTC timestamp) | `TC-021`, `TC-023` | `test_offline_and_sync_contracts.py` | Contract Verified; Backend Pending |
| `FR-3.5` | Handle partial sync failures and retry queued items | `TC-022`, `TC-025`, `TC-027` | `test_offline_and_sync_contracts.py` | Contract Verified; Backend Pending |
| `FR-4.1` | Bilingual Q&A interface (Telugu & English) | `TC-028`, `TC-032` | — | Pending Feature (AI/Frontend) |
| `FR-4.2` | Provider-agnostic Flask AI proxy (Gemini/Groq) | `TC-036` | — | Pending Feature (Backend/AI) |
| `FR-4.3` | Ground AI replies in Class 8 lesson context | `TC-029`, `TC-033`, `TC-035` | `docs/ai-content-guidelines.md` | Guidelines Ready; AI Pending |
| `FR-4.4` | Graceful fallback when offline or API unavailable | `TC-030`, `TC-031` | `docs/ai-content-guidelines.md` | Guidelines Ready; UI/AI Pending |
| `FR-4.5` | Quick-prompt suggestions | `TC-034` | — | Pending Feature (Frontend/AI) |
| `FR-5.1` | Summary metrics (completed, accuracy, study time, streak) | `TC-037`, `TC-038`, `TC-040`, `TC-043`, `TC-044` | — | Pending Feature (Frontend) |
| `FR-5.2` | Weak-topic "Review Recommended" flags | `TC-039` | — | Pending Feature (Frontend) |
| `FR-5.3` | Sync status summary (pending count, last synced) | `TC-041` | — | Pending Feature (Frontend) |
| `FR-5.4` | Per-lesson attempt history | `TC-042` | — | Pending Feature (Frontend) |

## 2. Non-Functional Requirements Traceability

| Req ID | Requirement Summary | Mapped Test IDs | Automated Coverage | Current Status |
| :--- | :--- | :--- | :--- | :--- |
| `NFR-1` | 100% offline core learning; zero external runtime fetches | `TC-008`, `TC-052` | `validate_lessons.py`, `validate_quizzes.py` | Data Verified; App Pending |
| `NFR-2` | Lightweight JSON payloads & fast mobile cold start | `TC-050` | `scripts/run_qa_checks.py` (size audit) | Data Verified (`~158 KB` total) |
| `NFR-3` | Atomic local writes & idempotent SQLite ingestion | `TC-017`, `TC-049` | `test_offline_and_sync_contracts.py` | Contract Verified; Impl Pending |
| `NFR-4` | Responsive 360px+ layout & clean Telugu glyph rendering | `TC-045` | `docs/accessibility-usability-checklist.md` | Pending Feature (Frontend) |
| `NFR-5` | Clear navigation, contrast, plain-language errors | `TC-009`, `TC-030` | `docs/accessibility-usability-checklist.md` | Pending Feature (Frontend) |
| `NFR-6` | No exposed API keys; input validation & XSS safety | `TC-036`, `TC-046`, `TC-047`, `TC-048`, `TC-051`, `TC-054` | `test_offline_and_sync_contracts.py` | Contract Verified; App Pending |
| `NFR-7` | Shared versioned JSON schema (`schemaVersion`) | `TC-053` | `validate_lessons.py`, `validate_quizzes.py` | Verified & Passing |
