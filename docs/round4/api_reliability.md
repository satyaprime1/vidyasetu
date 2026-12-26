# Round 4 API Reliability Framework

## Consistent Error Payloads & Request IDs
- `backend/services/validation.py` (`error_response`) and `backend/app.py` (`register_error_handlers`) now attach `"request_id": g.request_id` to **every** JSON error response (`400`, `403`, `404`, `405`, `409`, `413`, `429`, `500`, `502`, `503`, `504`) whenever `has_request_context()` is active.
- `backend/services/observability.py` also sets the `X-Request-ID` header on every HTTP response and logs `request_id`, `method`, `path`, `status`, and `duration_ms`.

## Error Scenarios Covered
- Malformed JSON or wrong `Content-Type` -> `400 Bad Request`
- Missing/invalid fields or data types -> `400 Bad Request`
- Oversized requests (`> MAX_CONTENT_LENGTH` or `> MAX_SYNC_BATCH_SIZE`) -> `413 Payload Too Large`
- Missing lesson/quiz/note/sync event -> `404 Not Found`
- Cross-student ownership violations (`/api/notes`, `/api/sync/events/<id>`, `/api/quiz/submit` `sync_event_id`) -> `403 Forbidden` / `409 Conflict`
- Rate limits (`/api/assistant`, `/api/quiz/submit`) -> `429 Too Many Requests` + `Retry-After`
- Database exceptions -> `500 Internal Server Error` (no raw stack traces or DB paths exposed)
- AI timeouts -> `504 Gateway Timeout`
