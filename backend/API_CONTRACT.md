# VidyaSetu Backend API Contract (Round 1 + Round 2)

This document describes all operational Round 1 and Round 2 REST API endpoints for **VidyaSetu – Offline-First AI Learning Companion**.

---

## 1. `GET /api/health` (Round 1 + 3.1 Non-Destructive Diagnostics)
Verifies that the Flask server is running, SQLite connectivity/schema readiness is healthy, and `PRAGMA quick_check(1)` passes. Pass `?details=true` to include `checks` metadata (`database`, `schema`, `integrity`). Every response across all endpoints also includes an `X-Request-ID` header.

- **Success Response (`200 OK`)**:
  ```json
  {
    "status": "success",
    "message": "VidyaSetu backend is running"
  }
  ```
- **Error Response (`503 Service Unavailable`)**:
  ```json
  {
    "status": "error",
    "message": "Database connectivity check failed"
  }
  ```

---

## 2. `GET /api/lessons` (Round 2 + Paginated Catalog)
Returns paginated lessons from SQLite ordered deterministically by `id ASC`, with optional filtering by `subject` and `class` (or `grade` alias).

- **Query Parameters (optional)**:
  - `subject` (`string`, non-empty, case-insensitive)
  - `class` (`string`, non-empty, case-insensitive, e.g., `Class 8`)
  - `grade` (`string`, alias for `class`; returns `400` if both `class` and `grade` are provided with conflicting values)
  - `q` (`string`, non-empty, max 100 chars; case-insensitive keyword search across `title`, `telugu_title`, `summary`, and `lesson_code`)
  - `page` (`integer >= 1`, default: `1`)
  - `limit` (`integer 1..50`, default: `10`, configurable via `DEFAULT_PAGE_SIZE` and `MAX_PAGE_SIZE`)
- **Example Requests**:
  - `GET /api/lessons?page=1&limit=10`
  - `GET /api/lessons?page=2&limit=10&subject=Mathematics`
- **Success Response (`200 OK`)**:
  ```json
  {
    "status": "success",
    "lessons": [
      {
        "id": 1,
        "lesson_code": "SCI-8-01",
        "title": "Force and Pressure",
        "telugu_title": "బలం మరియు పీడనం",
        "subject": "Science",
        "class": "Class 8",
        "language": "bilingual",
        "content_available": {
          "en": true,
          "te": true
        },
        "summary": "Basics of force and pressure.",
        "version": 1
      }
    ],
    "current_page": 1,
    "page_size": 10,
    "total_lessons": 1,
    "total_pages": 1,
    "has_next": false,
    "has_previous": false
  }
  ```
- **Pagination Behavior**:
  - Uses SQLite `LIMIT` and `OFFSET` with stable `ORDER BY id ASC`.
  - When `total_lessons == 0`, `total_pages` is `0`, `has_next` is `false`, and `has_previous` is `false`.
  - Requesting a `page` beyond `total_pages` returns `200 OK` with `lessons: []` and accurate metadata.
- **Error Responses**:
  - `400 Bad Request`: Unsupported query parameter, empty filter value, conflicting `class`/`grade`, non-positive `page`/`limit`, or `limit > MAX_PAGE_SIZE`.
  - `500 Internal Server Error`: Database failure.

---

## 3. `GET /api/lessons/<id>` (Round 2)
Retrieves complete lesson information and associated quiz questions (excluding server-side `correct_option`).

- **Path Parameter**: `id` (positive integer)
- **Success Response (`200 OK`)**:
  ```json
  {
    "status": "success",
    "lesson": {
      "id": 1,
      "lesson_code": "SCI-8-01",
      "title": "Force and Pressure",
      "telugu_title": "బలం మరియు పీడనం",
      "subject": "Science",
      "class": "Class 8",
      "language": "bilingual",
      "content_available": {"en": true, "te": true},
      "summary": "...",
      "content_en": "...",
      "content_te": "...",
      "version": 1,
      "created_at": "2026-12-26 17:00:00",
      "updated_at": "2026-12-26 17:00:00",
      "quiz": {
        "id": 1,
        "title": "Force Quiz",
        "questions": [
          {
            "id": 1,
            "question_text": "What is the SI unit of force?",
            "options": ["Newton", "Joule", "Watt", "Pascal"]
          }
        ]
      }
    }
  }
  ```
- **Error Responses**:
  - `400 Bad Request`: Non-integer or non-positive `lesson_id`.
  - `404 Not Found`: Lesson does not exist.
  - `500 Internal Server Error`: Database failure.

---

## 4. `POST /api/quiz/submit` (Round 2 + Round 3 Explanations & Response Persistence)
Grades a student's quiz submission on the server against `quiz_questions.correct_option`, persists the attempt in `quiz_attempts`, and persists per-question answers in `quiz_responses`. Any client-supplied `score` is ignored.

- **Request Body (`application/json`)**:
  - Required: `student_id` (string), `quiz_id` (positive int), `answers` (object `{question_id: selected_option}` or list `[{"question_id": 1, "selected_option": "Newton"}]`)
  - Optional: `sync_event_id` (string; duplicate submissions with the same `sync_event_id` return `200 OK` with `duplicate_submission: true`)
- **Success Response (`201 Created` for new attempt, `200 OK` for duplicate `sync_event_id`)**:
  ```json
  {
    "status": "success",
    "duplicate_submission": false,
    "attempt": {
      "attempt_id": 1,
      "quiz_id": 1,
      "lesson_id": 1,
      "student_id": "stu_101",
      "score": 1,
      "total_questions": 2,
      "correct_count": 1,
      "incorrect_count": 1,
      "percentage": 50.0,
      "feedback": "Needs revision. Revisit the lesson and try the quiz again.",
      "results": [
        {"question_id": 1, "is_correct": true, "explanation": "..."},
        {"question_id": 2, "is_correct": false, "explanation": "..."}
      ],
      "sync_event_id": "quiz_..."
    }
  }
  ```

---

## 4A. `POST /api/quiz/generate` (Round 3 AI-Generated Quiz Storage)
Receives, validates, and stores AI-generated quiz questions for a lesson in `quizzes` and `quiz_questions` (keeping `correct_answer` and `explanation` on the server).

- **Request Body (`application/json`)**:
  - Required: `lesson_id` (positive int), `questions` (non-empty list of `{question_text, question_type ('mcq'|'multiple_choice'|'true_false'), options (>=2 unique strings), correct_answer, explanation}`)
  - Optional: `title`, `subject` / `topic`, `difficulty` (`easy` | `medium` | `hard`)
- **Success Response (`201 Created`)**: Returns `{"status": "success", "quiz": {"quiz_id": ..., "lesson_id": ..., "question_count": ..., "questions": [...]}}` (without answer keys).
- **Error Responses**: `400 Bad Request`, `404 Not Found`, `500 Internal Server Error`.

---

## 4B. `GET /api/quiz/attempts` (Round 3 Quiz Attempt History)
Returns past quiz attempts and topic-wise performance for a student without exposing unattempted answer keys.

- **Query Parameters**: `student_id` (required), `lesson_id` (optional positive int)
- **Success Response (`200 OK`)**: `{"status": "success", "student_id": "...", "attempts": [...], "topic_results": [...]}`
- **Error Responses**: `400 Bad Request`, `500 Internal Server Error`.
- **Error Responses**:
  - `400 Bad Request`: Missing/invalid fields, unknown or missing `question_id`, invalid answer option.
  - `404 Not Found`: `quiz_id` does not exist.
  - `500 Internal Server Error`: Database failure.

---

## 5. `POST /api/progress` & `GET /api/progress[/<student_id>]` (Round 2 + Round 3)
- `POST /api/progress` persists student lesson progress in `learning_progress`, supports `is_revision` (boolean, increments `revision_count` and logs `lesson_revision` activity), and links the authoritative server-graded `quiz_attempts` record.
- `GET /api/progress?student_id=<id>` and `GET /api/progress/<student_id>` return `completed_lessons`, `pending_lessons`, `quiz_attempts_count`, `quiz_scores`, `topic_performance`, `recent_activity`, and `revision_activity`.

- **Request Body (`application/json`)**:
  - Required: `student_id` (string), `lesson_id` (positive int), `status` (`not_started` | `in_progress` | `completed`)
  - Optional: `completion_percent` (int `0..100`), `activity_timestamp` (valid ISO-8601 timestamp string, persisted to `learning_progress.last_accessed_at`; defaults to current UTC ISO-8601 if omitted), `sync_event_id` (string), `quiz_attempt_id` (positive int)
- **Success Response (`200 OK`)**:
  ```json
  {
    "status": "success",
    "progress": {
      "student_id": "stu_101",
      "lesson_id": 1,
      "status": "completed",
      "completion_percent": 100,
      "activity_timestamp": "2026-12-26T12:00:00Z",
      "sync_event_id": "prog_...",
      "verified_quiz_attempt_id": 1,
      "verified_quiz_score": 50.0
    }
  }
  ```
- **Error Responses**:
  - `400 Bad Request`: Missing/invalid fields, invalid `status`, or invalid `completion_percent`.
  - `404 Not Found`: Referenced `lesson_id` or `quiz_attempt_id` does not exist.
  - `409 Conflict`: Conflicting `sync_event_id`.
  - `500 Internal Server Error`: Database failure.

---

## 6. `POST /api/sync` (Round 2 + Bulk-Optimized)
Processes batched offline activity events using bulk pre-fetching and `executemany` inside a single SQLite transaction, with per-event `SAVEPOINT` fallback on concurrent `IntegrityError`. Duplicate `event_id`s (both intra-batch and previously synced) are safely skipped without creating duplicate rows; invalid events are rejected and reported in `rejected_events`.

- **Batch Limit**: Maximum `MAX_SYNC_BATCH_SIZE` events per request (default: `1000`). Requests exceeding this limit return `413 Payload Too Large`.
- **Request Body (`application/json`)**:
  - Required: `student_id` (string), `events` (non-empty list of `{event_id, event_type, entity_type, entity_id, payload, client_timestamp}`)
  - Supported `entity_type` values: `learning_progress`, `quiz_attempts`, `notes`, `activity`
- **Success / Partial Response (`200 OK`)**:
  ```json
  {
    "status": "partial",
    "applied_event_ids": ["evt_1"],
    "skipped_duplicate_ids": [],
    "rejected_events": [
      {
        "index": 1,
        "event_id": "evt_bad",
        "reason": "Referenced lesson_id 999 does not exist"
      }
    ],
    "conflicts": [],
    "event_results": [
      {
        "event_id": "evt_1",
        "lifecycle_state": "processed",
        "newly_processed": true,
        "already_processed": false,
        "retryable": false,
        "attempts": 1,
        "rejection_reason": null,
        "conflict_reason": null
      }
    ]
  }
  ```
- **Error Responses**:
  - `400 Bad Request`: Invalid top-level body, empty `events`, or all events in the batch rejected.
  - `413 Payload Too Large`: `events` array exceeds `MAX_SYNC_BATCH_SIZE`.
  - `500 Internal Server Error`: Database failure.

### `GET /api/sync/events/<event_id>?student_id=<id>` (Round 4 Event Lifecycle Status)
Returns persistent lifecycle metadata (`lifecycle_state`, `payload_hash`, `processing_attempts`, `received_at`, `last_attempt_at`, `processed_at`, `last_error_code`, `conflict_reason`) for an event owned by `student_id` (`403` if owned by another student, `404` if missing).

---

## 6A. `GET /api/sync/lessons/manifest` (Offline Content Versioning)
Returns the current lesson synchronization state calculated from SQLite.

- **Success Response (`200 OK`)**:
  ```json
  {
    "success": true,
    "current_version": 125,
    "total_lessons": 50,
    "generated_at": "2026-12-27T01:35:00+00:00"
  }
  ```
- **Error Response**:
  - `500 Internal Server Error`: Database failure (without exposing stack traces).

---

## 6B. `GET /api/sync/lessons/changes` (Incremental Lesson Sync)
Returns paginated lesson changes (`upsert` or `delete`) after `since_version` inside a consistent SQLite read snapshot.

- **Query Parameters (optional)**:
  - `since_version` (`integer >= 0`, default: `0`)
  - `limit` (`integer 1..500`, default: `100`, configurable via `DEFAULT_LESSON_SYNC_LIMIT` / `MAX_LESSON_SYNC_LIMIT`)
- **Example Request**:
  - `GET /api/sync/lessons/changes?since_version=0&limit=100`
- **Success Response (`200 OK`)**:
  ```json
  {
    "success": true,
    "changes": [
      {
        "version": 1,
        "lesson_id": 1,
        "operation": "upsert",
        "content_hash": "a3f1...",
        "lesson": {
          "id": 1,
          "lesson_code": "SCI-8-01",
          "subject": "Science",
          "class": "Class 8",
          "title": "Force and Pressure",
          "telugu_title": "బలం మరియు పీడనం",
          "summary": "...",
          "content_en": "...",
          "content_te": "...",
          "version": 1,
          "language": "bilingual",
          "content_available": {"en": true, "te": true}
        },
        "changed_at": "2026-12-27 01:35:00"
      },
      {
        "version": 2,
        "lesson_id": 2,
        "operation": "delete",
        "content_hash": null,
        "changed_at": "2026-12-27 01:36:00"
      }
    ],
    "next_cursor": 2,
    "current_version": 2,
    "has_more": false
  }
  ```
- **Error Responses**:
  - `400 Bad Request`: Unsupported query parameter, negative/malformed `since_version`, or invalid/`limit > MAX_LESSON_SYNC_LIMIT`.
  - `500 Internal Server Error`: Database failure.

---

## 7. `GET /api/insights` (Round 2)
Computes real learning insights from SQLite `lessons`, `learning_progress`, and `quiz_attempts`.

- **Query Parameter**: `student_id` (required, non-empty string)
- **Revision Threshold Assumption**: Configurable via `REVISION_SCORE_THRESHOLD` (default `60.0%`). Topics with average quiz percentage `< 60.0%` or `in_progress` lessons with `completion_percent < 60%` are flagged for revision.
- **Success Response (`200 OK`)**:
  ```json
  {
    "status": "success",
    "student_id": "stu_101",
    "completed_lessons": 1,
    "total_lessons": 2,
    "quiz_attempts": 1,
    "average_quiz_score": 50.0,
    "revision_threshold_percent": 60.0,
    "topics_requiring_revision": [
      {
        "lesson_id": 1,
        "title": "Force and Pressure",
        "subject": "Science",
        "average_score": 50.0,
        "reason": "Average quiz score below 60.0% threshold"
      }
    ]
  }
  ```
- **Error Responses**:
  - `400 Bad Request`: Missing or empty `student_id`.
  - `500 Internal Server Error`: Database failure.

---

## 8. `POST /api/assistant` (Round 2 AI Provider Interface)
Validates student question requests and delegates to a registered `AssistantProvider` (`services/ai_provider.py`). Does not fabricate AI answers when no provider is connected.

- **Request Body (`application/json`)**:
  - Required: `question` (non-empty string)
  - Optional: `language` / `preferred_language` (`en` | `te` | `bilingual`, default `bilingual`), `lesson_id` (positive int), `lesson_context` (string or object)
- **Success Response (`200 OK`, when provider is registered)**:
  ```json
  {
    "status": "success",
    "answer": "...",
    "language": "bilingual",
    "source": "gemini",
    "error": null
  }
  ```
- **Unavailable Provider Response (`503 Service Unavailable`, default when no AI provider is connected)**:
  ```json
  {
    "status": "unavailable",
    "answer": null,
    "language": "bilingual",
    "source": "none",
    "error": {
      "code": "AI_PROVIDER_UNAVAILABLE",
      "message": "AI assistant provider is not connected yet."
    }
  }
  ```
- **Error Responses**:
  - `400 Bad Request`: Missing/invalid `question`, unsupported `language`, or invalid `lesson_id`.
  - `404 Not Found`: Referenced `lesson_id` does not exist.
  - `502 Bad Gateway`: Registered AI provider raised an error.
  - `500 Internal Server Error`: Database failure while loading `lesson_context`.
  - `502 Bad Gateway`: Registered AI provider connection error or malformed response (`AI_PROVIDER_INVALID_RESPONSE`).
  - `504 Gateway Timeout`: Registered AI provider exceeded `AI_PROVIDER_TIMEOUT_SECONDS` (`AI_PROVIDER_TIMEOUT`).

---

## 9. `GET /api/recommendations` (Round 3 Adaptive Learning Recommendations)
Generates deterministic, ranked revision recommendations from stored `quiz_responses`, `quiz_attempts`, `learning_progress`, and `activity_events`. Does not invoke Gemini (AI recommendation generation remains separate under Sai Harshini's module).

- **Query Parameter**: `student_id` (required, non-empty string)
- **Success Response (`200 OK`)**:
  ```json
  {
    "status": "success",
    "student_id": "stu_101",
    "has_history": true,
    "recommendations": [
      {
        "lesson_id": 1,
        "topic_name": "Force and Pressure",
        "subject": "Science",
        "recommendation": "Revise 'Force and Pressure' and retake its practice quiz.",
        "reason": "2 incorrect quiz answers recorded; average quiz score 0.0% is below 60.0%",
        "priority": "high",
        "score_percent": 0.0,
        "incorrect_count": 2
      }
    ]
  }
  ```
- **Error Responses**: `400 Bad Request` (missing `student_id`), `500 Internal Server Error`.

---

## 10. `/api/notes` (Student Bilingual Study Notes CRUD)
- `GET /api/notes?student_id=<id>&lesson_id=<id>&language=<en|te|bilingual>&page=1&limit=10`: Lists paginated notes ordered by `updated_at DESC, id DESC`.
- `POST /api/notes`: Creates a note (`student_id`, `title`, `body`, optional `lesson_id`, `language`, `sync_event_id` with idempotent `200`/`409` handling).
- `PUT / PATCH /api/notes/<id>`: Updates a note owned by `student_id` (`403` if owned by another student, `404` if missing).
- `DELETE /api/notes/<id>?student_id=<id>`: Deletes a note owned by `student_id` (`403`/`404`).

---

## 11. Student Data Backup, Restore & Recovery (Protected Flask CLI — No Public HTTP Routes)
Because VidyaSetu does not yet have a student authentication/authorization layer, student backup and restore endpoints (`GET /api/students/<id>/backup`, `POST /api/students/<id>/restore`) are **intentionally not exposed as public HTTP routes**.

Backup, validation, and merge-restoration are provided through `services/backup_service.py`, `services/restore_service.py`, and protected Flask CLI commands:
- `flask backup-export --student-id <id> --output <path>`
- `flask backup-validate --input <path> [--student-id <id>]`
- `flask backup-restore --input <path> [--student-id <id>] [--dry-run]`

---

## 12. Learning Data Integrity & Safe Recovery (Protected Flask CLI)
Integrity auditing and safe recovery are exposed via protected Flask CLI commands (`cli/integrity_cli.py`) rather than unauthenticated public HTTP endpoints:
- `flask integrity-audit [--json]`
- `flask integrity-recovery [--dry-run | --apply] [--audit-id <id>]`

See `docs/round4/data_integrity_recovery.md` for integrity categories, severity levels, deterministic repair rules, and benchmark results.

---

## 13. Student Data Portability & Cross-Device Migration (Protected Flask CLI)
Because VidyaSetu does not yet have student authentication/authorization, `GET /api/students/<student_id>/export`, `POST /api/students/<student_id>/import/preview`, and `POST /api/students/<student_id>/import` are reserved for future authenticated integration and are **not exposed publicly**.

Protected Flask CLI commands (`cli/student_data_cli.py`):
- `flask student-export --student-id <id> --output <path>`
- `flask student-import-preview --input <path> [--student-id <id>]`
- `flask student-import --input <path> [--student-id <id>] [--apply]`

See `docs/round4/student_data_portability.md` for package format, deterministic SHA-256 checksum rules, natural-key parent-child mapping (`lesson_code`, `sync_event_id`, `question_text`), and benchmark results.

### Backup Format (`format_version: "1.0"`, `schema_version: "3.2"`)
```json
{
  "metadata": {
    "backup_id": "bkp_...",
    "format_version": "1.0",
    "schema_version": "3.2",
    "student_id": "stu_101",
    "exported_at": "2026-12-27T03:45:00+00:00",
    "record_counts": {"learning_progress": 1, "quiz_attempts": 1, "quiz_responses": 2, "activity_events": 1, "notes": 1, "recommendations_snapshot": 0}
  },
  "checksum": "<64-char SHA-256 hex digest of canonical payload>",
  "payload": {
    "format_version": "1.0",
    "schema_version": "3.2",
    "backup_id": "bkp_...",
    "student_id": "stu_101",
    "exported_at": "2026-12-27T03:45:00+00:00",
    "record_counts": {},
    "data": {
      "learning_progress": [],
      "quiz_attempts": [],
      "quiz_responses": [],
      "activity_events": [],
      "notes": [],
      "recommendations_snapshot": []
    }
  }
}
```

---

## 14. Managed SQLite Backup Lifecycle & Disaster Recovery (Protected Flask CLI — Round 4.2)
Whole-database SQLite backup, retention, and disaster-recovery operations are restricted to protected Flask CLI commands (`cli/disaster_recovery_cli.py`) and are **not exposed as public HTTP endpoints**.

Protected Flask CLI commands:
- `flask backup-create`
- `flask backup-list [--include-deleted]`
- `flask backup-verify --backup-id <id>`
- `flask backup-retention [--dry-run | --apply] [--max-count N] [--max-age-days N]`
- `flask backup-restore-check --backup-id <id>`
- `flask db-backup-restore --backup-id <id> --confirm`

See `docs/round4/backup_lifecycle.md`, `docs/round4/disaster_recovery.md`, and `docs/round4/backup_benchmarks.md` for table schemas (`managed_backups`, `backup_retention_log`, `disaster_restore_log`), safety guarantees, and benchmark results.

---

## 15. Student Authentication, Authorization & Authenticated Portability

### Authentication Endpoints (`/api/auth/*`)
- `POST /api/auth/enroll` — `{ "enrollment_token": "...", "username": "...", "password": "..." }` -> `201` with sanitized `account` (student ID and role come strictly from the verified token).
- `POST /api/auth/login` — `{ "username": "...", "password": "..." }` -> `200` with `access_token`, `refresh_token`, `token_type: "Bearer"`, `access_token_expires_at`, `refresh_token_expires_at`, `student`, `role`.
- `POST /api/auth/refresh` — `{ "refresh_token": "..." }` -> `200` with rotated token pair (`401` and full family revocation on replay).
- `POST /api/auth/logout` — `Authorization: Bearer <access_token>` (and/or `{ "refresh_token": "..." }`) -> `200`.
- `GET /api/auth/me` — `Authorization: Bearer <access_token>` -> `200` with `account`, `student_id`, `role`.

### Protected Student & Admin/Service Headers
- Student endpoints (`/api/progress*`, `/api/quiz/submit`, `/api/quiz/attempts`, `/api/recommendations`, `/api/insights`, `/api/notes*`, `/api/sync*`, `/api/assistant`) require `Authorization: Bearer <access_token>`. Cross-student `student_id` access returns `403`.
- `POST /api/quiz/generate` requires an `admin` Bearer token or `X-Internal-Service-Key: <INTERNAL_SERVICE_API_KEY>`.
- `GET /api/health?details=true` requires an `admin` Bearer token.

### Authenticated Student Data Portability (`/api/students/me/*`)
- `GET /api/students/me/export` — Exports portability package for the authenticated student.
- `POST /api/students/me/import/preview` — Dry-run preview scoped to the authenticated student (`403` on cross-student package).
- `POST /api/students/me/import` — Transactional import scoped to the authenticated student (`409` on duplicate package).

See `docs/round4/authentication_architecture.md` and `docs/round4/security_and_access_control.md` for full token lifecycle, CLI provisioning (`flask auth-create-enrollment`), and production rules.

---

## 16. Executable OpenAPI 3.1 Contract & Compatibility Guard (Round 5)
- Machine-readable contract: `docs/round5/backend/openapi.json` (baseline: `docs/round5/backend/openapi.baseline.json`).
- Standardized error payload includes `status: "error"`, `error_code`, `message`, and `request_id`.
- CLI verification: `flask api-contract-check` and `flask api-contract-report`.
- Consumer & AI integration guides: `docs/round5/backend/frontend_contract.md` and `docs/round5/backend/ai_contract.md`.

---

## 17. Personalized Study Planner & Learning Goals (5.1)
All endpoints require `Authorization: Bearer <access_token>` and enforce student ownership (`403` on cross-student access):
- `POST /api/study-plans`, `GET /api/students/<student_id>/study-plans`, `GET /api/study-plans/<plan_id>`, `PATCH /api/study-plans/<plan_id>`
- `POST /api/study-plans/<plan_id>/sessions`, `GET /api/study-plans/<plan_id>/sessions`, `PATCH /api/study-sessions/<session_id>`
- `POST /api/study-sessions/<session_id>/start`, `/pause`, `/resume`, `/complete`
- `GET /api/students/<student_id>/study-goals`, `GET /api/students/<student_id>/study-planner/upcoming`, `GET /api/students/<student_id>/study-planner/overview`

See `docs/round5/study_planner_implementation.md` and `docs/round5/study_planner_frontend_integration.md` for schemas, lifecycle transitions, and streak formulas.

---

## 18. Learning Insights, Early-Warning & Reporting (Round 5)
- Student-scoped (`@require_auth()` + ownership): `GET /api/insights/student/<student_id>`, `/trends`, `/risk`, `/topics`, `/report?format=json|csv`
- Admin-only (`role == "admin"`): `GET /api/insights/overview`, `/api/insights/overview/report?format=json|csv`

See `docs/round5/backend/learning_insights_api.md` and `docs/round5/backend/learning_insights_benchmarks.md`.

---

## 19. Round 6 Sync Batch Tracking, Conflict Review & AI Context
- `POST /api/sync` accepts optional `client_batch_id` for idempotent batch replay and returns `batch_id` and `idempotent_replay`.
- `GET /api/sync/batches`, `GET /api/sync/batches/<batch_id>`, `GET /api/sync/conflicts`, `POST /api/sync/conflicts/<event_id>/resolve`, `GET /api/sync/retryable` (`@require_auth()` + ownership).
- `GET /api/sync/diagnostics` (`admin` only).
- `GET /api/health/ready` and `GET /api/assistant/context/<student_id>`.

See `docs/round6/backend/api_changes.md` and `docs/round6/backend/ai_integration_contract.md`.


---

## Round 7: Unified Learner Evidence Endpoints

- `GET /api/v1/students/<student_id>/evidence`
- `GET /api/v1/students/<student_id>/evidence/summary`
- `GET /api/v1/students/<student_id>/evidence/history`
- `GET /api/v1/students/<student_id>/evidence/topics`
- `GET /api/v1/students/<student_id>/evidence/types`

All 5 endpoints require Bearer authentication (student owner or admin) or `X-Internal-Service-Key` and are validated in `docs/round5/backend/openapi.json` (`67` total operations).

### Round 7 Timeline & Reporting Endpoints
- `GET /api/v1/students/<student_id>/timeline`
- `GET /api/v1/students/<student_id>/learning-summary`
- `GET /api/v1/students/<student_id>/activity-report`
- `GET /api/v1/students/<student_id>/topic-history`
- `GET /api/v1/students/<student_id>/progress-comparison`

Validated in `docs/round5/backend/openapi.json` (`72` total operations).
- `GET /api/v1/students/<student_id>/assessment-report`
- `GET /api/v1/students/<student_id>/evidence/quality`
- `GET /api/v1/students/evidence/diagnostics`

Validated in `docs/round5/backend/openapi.json` (`75` total operations).

### Round 7 Revision Scheduling & Plan Generation Endpoints
- `GET /api/v1/students/<student_id>/revision-schedule`
- `POST /api/v1/students/<student_id>/revision-sessions`
- `PATCH /api/v1/students/<student_id>/revision-sessions/<revision_id>`
- `POST /api/v1/students/<student_id>/study-plans/generate`
- `GET /api/v1/students/<student_id>/study-planning/analytics`

Validated in `docs/round5/backend/openapi.json` (`80` total operations).

### Unified Notification & Event Management Endpoints
- `GET /api/v1/students/<student_id>/notifications`
- `POST /api/v1/students/<student_id>/notifications/sync`
- `PATCH /api/v1/students/<student_id>/notifications/<notification_id>/read`
- `POST /api/v1/students/<student_id>/notifications/read-all`
- `GET /api/v1/students/<student_id>/notification-preferences`
- `PUT /api/v1/students/<student_id>/notification-preferences`

Validated in `docs/round5/backend/openapi.json` (`102` total operations).

### Background Job & Admin Monitoring Endpoints
- `POST /api/v1/jobs`
- `GET /api/v1/jobs`
- `GET /api/v1/jobs/<job_id>`
- `POST /api/v1/jobs/<job_id>/execute`
- `POST /api/v1/jobs/<job_id>/retry`
- `POST /api/v1/jobs/recover`
- `GET /api/v1/admin/monitoring`

Validated in `docs/round5/backend/openapi.json` (`109` total operations).

### Round 8 Adaptive Multimodal Learning Studio Endpoints
- `POST /api/v1/multimodal/packages`
- `GET /api/v1/multimodal/packages`
- `GET /api/v1/multimodal/packages/<package_id>`
- `PATCH /api/v1/multimodal/packages/<package_id>`
- `GET /api/v1/multimodal/packages/<package_code>/versions`
- `POST /api/v1/multimodal/packages/<package_id>/assets`
- `GET /api/v1/multimodal/packages/<package_id>/assets`
- `GET /api/v1/multimodal/packages/<package_id>/manifest`
- `GET /api/v1/multimodal/sync/updates`
- `POST /api/v1/students/<student_id>/multimodal-activities`
- `GET /api/v1/students/<student_id>/multimodal-activities`

Validated in `docs/round5/backend/openapi.json` (`120` total operations).
- `GET /api/v1/multimodal/packages/<package_code>/compare`
- `POST /api/v1/multimodal/packages/<package_id>/manifest/verify`
- `GET /api/v1/multimodal/health`

Validated in `docs/round5/backend/openapi.json` (`123` total operations).

### Round 9 Integration Health & Data Governance Endpoints
- `POST /api/v1/integrations/events`
- `GET /api/v1/integrations/events`
- `GET /api/v1/integrations/health`
- `PATCH /api/v1/integrations/events/<event_row_id>/resolve`
- `GET /api/v1/governance/retention-policy`
- `PUT /api/v1/governance/retention-policy`
- `GET /api/v1/governance/students/<student_id>/preview`
- `GET /api/v1/governance/audit-log`

Validated in `docs/round5/backend/openapi.json` (`131` total operations).
- `POST /api/v1/multimodal/packages/<package_id>/validate`
- `GET /api/v1/multimodal/packages/incomplete`

Validated in `docs/round5/backend/openapi.json` (`133` total operations).
