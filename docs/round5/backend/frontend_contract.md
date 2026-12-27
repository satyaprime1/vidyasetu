# Frontend Consumer Integration Contract (Nihitha)

## 1. Authentication & Headers
- Public endpoints (`GET /api/lessons`, `GET /api/lessons/<lesson_id>`, `GET /api/sync/lessons/manifest`, `GET /api/sync/lessons/changes`, `GET /api/health`) require no `Authorization` header.
- All student-scoped endpoints require `Authorization: Bearer <access_token>` obtained from `POST /api/auth/login` (after one-time `POST /api/auth/enroll`).
- On `401` (`token_expired`), call `POST /api/auth/refresh` with `refresh_token`. Never reuse a previously rotated `refresh_token` (replay revokes the session family).

## 2. Core Consumer Contracts
1. **Lessons (`GET /api/lessons`)**: Returns `{lessons, current_page, page_size, total_lessons, total_pages, has_next, has_previous}`.
2. **Progress (`POST /api/progress`, `GET /api/progress`, `GET /api/progress/<student_id>`)**: `POST` accepts `{lesson_id, status, completion_percent?, activity_timestamp?, is_revision?}`. Cross-student `student_id` returns `403`.
3. **Quiz (`POST /api/quiz/submit`, `GET /api/quiz/attempts`)**: `POST` returns `201` with `{status, duplicate_submission, attempt: {attempt_id, score, total_questions, percentage, feedback, results}}`. Server-side grading is authoritative.
4. **Recommendations (`GET /api/recommendations`)**: Returns `{status, student_id, recommendations}`.
5. **Offline Sync (`POST /api/sync`)**: Accepts `{events: [...]}` with unique `event_id`s. Duplicate submissions are acknowledged safely in `skipped_duplicate_ids`; conflicting payloads appear in `conflicts`.
6. **Student Portability (`GET /api/students/me/export`, `POST /api/students/me/import/preview`, `POST /api/students/me/import`)**: Scoped strictly to the authenticated student; cross-student packages return `403`.

## 3. Open Coordination Items for Nihitha
- Attach `Authorization: Bearer <access_token>` to all student API calls and implement automatic refresh on `401`.
- Handle standardized `error_code` and `request_id` in UI error banners.
