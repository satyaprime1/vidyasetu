# VidyaSetu Backend API Contract (Round 1 + Round 2)

This document describes all operational Round 1 and Round 2 REST API endpoints for **VidyaSetu – Offline-First AI Learning Companion**.

---

## 1. `GET /api/health` (Round 1)
Verifies that the Flask server is running and SQLite database connectivity is healthy.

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
    "message": "Database connectivity check failed: <details>"
  }
  ```

---

## 2. `GET /api/lessons` (Round 2 + Paginated Catalog)
Returns paginated lessons from SQLite ordered deterministically by `id ASC`, with optional filtering by `subject` and `class` (or `grade` alias).

- **Query Parameters (optional)**:
  - `subject` (`string`, non-empty, case-insensitive)
  - `class` (`string`, non-empty, case-insensitive, e.g., `Class 8`)
  - `grade` (`string`, alias for `class`; returns `400` if both `class` and `grade` are provided with conflicting values)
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

## 4. `POST /api/quiz/submit` (Round 2 Addition)
Grades a student's quiz submission on the server against `quiz_questions.correct_option` and persists the attempt in `quiz_attempts`. Any client-supplied `score` is ignored.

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
      "percentage": 50.0,
      "feedback": "Needs revision. Revisit the lesson and try the quiz again.",
      "results": [
        {"question_id": 1, "is_correct": true},
        {"question_id": 2, "is_correct": false}
      ],
      "sync_event_id": "quiz_..."
    }
  }
  ```
- **Error Responses**:
  - `400 Bad Request`: Missing/invalid fields, unknown or missing `question_id`, invalid answer option.
  - `404 Not Found`: `quiz_id` does not exist.
  - `500 Internal Server Error`: Database failure.

---

## 5. `POST /api/progress` (Round 2)
Persists student lesson progress in `learning_progress`. **Never trusts a client-submitted `quiz_score`**; instead links the authoritative server-graded `quiz_attempts` record for `(student_id, lesson_id)` (or optional `quiz_attempt_id`).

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
    "conflicts": []
  }
  ```
- **Error Responses**:
  - `400 Bad Request`: Invalid top-level body, empty `events`, or all events in the batch rejected.
  - `413 Payload Too Large`: `events` array exceeds `MAX_SYNC_BATCH_SIZE`.
  - `500 Internal Server Error`: Database failure.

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
