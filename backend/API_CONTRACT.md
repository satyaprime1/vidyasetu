# VidyaSetu Backend API Contract

This document defines the Round 1 operational endpoint and the planned Round 2+ REST API contracts for **VidyaSetu – Offline-First AI Learning Companion**.

---

## Operational in Round 1

### `GET /api/health`
Verifies that the Flask server is running and SQLite database connectivity is healthy.

- **Request**: No parameters or body required.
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

## Planned Endpoints (Future Rounds — Not Implemented in Round 1)

### 1. `GET /api/lessons`
Retrieves available Class 8 curriculum lessons, optionally filtered by subject or grade.

- **Query Parameters (optional)**:
  - `subject` (`string`, e.g., `Science`, `Mathematics`)
  - `grade` (`string`, default: `Class 8`)
- **Success Response (`200 OK`)**:
  ```json
  {
    "status": "success",
    "lessons": [
      {
        "id": 1,
        "lesson_code": "SCI-8-01",
        "subject": "Science",
        "grade": "Class 8",
        "title": "Force and Pressure",
        "telugu_title": "బలం మరియు పీడనం",
        "summary": "Introduction to force, contact/non-contact forces, and pressure.",
        "version": 1
      }
    ]
  }
  ```
- **Error Responses**:
  - `400 Bad Request`: Invalid filter parameter.
  - `500 Internal Server Error`: Unexpected database or server failure.

---

### 2. `GET /api/lessons/<id>`
Retrieves full lesson content in English and Telugu for a specific lesson ID.

- **Path Parameter**:
  - `id` (`integer`, required)
- **Success Response (`200 OK`)**:
  ```json
  {
    "status": "success",
    "lesson": {
      "id": 1,
      "lesson_code": "SCI-8-01",
      "subject": "Science",
      "grade": "Class 8",
      "title": "Force and Pressure",
      "telugu_title": "బలం మరియు పీడనం",
      "summary": "Introduction to force, contact/non-contact forces, and pressure.",
      "content_en": "...",
      "content_te": "...",
      "version": 1,
      "created_at": "2026-12-26 17:00:00",
      "updated_at": "2026-12-26 17:00:00"
    }
  }
  ```
- **Error Responses**:
  - `404 Not Found`: `{"status": "error", "message": "Lesson not found"}`
  - `500 Internal Server Error`: Unexpected database or server failure.

---

### 3. `POST /api/progress`
Records or updates a student's progress for a lesson.

- **Request Body (`application/json`)**:
  - Required fields: `student_id`, `lesson_id`, `status` (`not_started` | `in_progress` | `completed`), `completion_percent` (`0..100`), `sync_event_id`
  ```json
  {
    "student_id": "stu_101",
    "lesson_id": 1,
    "status": "in_progress",
    "completion_percent": 60,
    "sync_event_id": "evt_progress_001"
  }
  ```
- **Success Response (`200 OK`)**:
  ```json
  {
    "status": "success",
    "progress": {
      "student_id": "stu_101",
      "lesson_id": 1,
      "status": "in_progress",
      "completion_percent": 60,
      "sync_event_id": "evt_progress_001"
    }
  }
  ```
- **Error Responses**:
  - `400 Bad Request`: Missing required field, invalid `status`, or `completion_percent` out of range.
  - `404 Not Found`: Referenced `lesson_id` does not exist.

---

### 4. `POST /api/sync`
Accepts batched offline activity events from the client and performs idempotent, conflict-safe synchronization.

- **Request Body (`application/json`)**:
  - Required fields: `student_id`, `events` (array of event objects with `event_id`, `event_type`, `entity_type`, `entity_id`, `payload`, `client_timestamp`)
  ```json
  {
    "student_id": "stu_101",
    "events": [
      {
        "event_id": "evt_uuid_1001",
        "event_type": "quiz_submitted",
        "entity_type": "quiz_attempts",
        "entity_id": "quiz_1",
        "payload": {
          "lesson_id": 1,
          "score": 8,
          "total_questions": 10
        },
        "client_timestamp": "2026-12-26T10:30:00Z"
      }
    ]
  }
  ```
- **Success Response (`200 OK`)**:
  ```json
  {
    "status": "success",
    "applied_event_ids": ["evt_uuid_1001"],
    "skipped_duplicate_ids": [],
    "conflicts": []
  }
  ```
- **Error Responses**:
  - `400 Bad Request`: Missing `student_id`, malformed `events` array, or missing `event_id`.
  - `409 Conflict`: Unresolvable state conflict reported in `conflicts`.

---

### 5. `GET /api/insights`
Returns aggregated learning insights for a student based on lesson progress and quiz attempts.

- **Query Parameters**:
  - `student_id` (`string`, required)
- **Success Response (`200 OK`)**:
  ```json
  {
    "status": "success",
    "student_id": "stu_101",
    "completed_lessons": 3,
    "average_quiz_score": 82.5,
    "recommended_topics": ["Force and Pressure"]
  }
  ```
- **Error Responses**:
  - `400 Bad Request`: Missing `student_id` query parameter.

---

### 6. `POST /api/assistant`
Generates Class 8 bilingual (Telugu and English) explanations for student questions.

- **Request Body (`application/json`)**:
  - Required fields: `student_id`, `question`, `language` (`en` | `te` | `bilingual`)
  - Optional fields: `lesson_id`
  ```json
  {
    "student_id": "stu_101",
    "lesson_id": 1,
    "question": "What is the difference between force and pressure?",
    "language": "bilingual"
  }
  ```
- **Success Response (`200 OK`)**:
  ```json
  {
    "status": "success",
    "answer_en": "...",
    "answer_te": "..."
  }
  ```
- **Error Responses**:
  - `400 Bad Request`: Missing `student_id` or `question`, or unsupported `language`.
  - `503 Service Unavailable`: Upstream AI provider unavailable.
