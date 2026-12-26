# Round 4 Security & Input Validation Report

## Safeguards Verified in Source Code
1. **Parameterized SQL Everywhere**: All route and service queries use `?` parameter binding; `LIKE` queries in `routes/lessons.py` escape `%`, `_`, and `\`.
2. **Cross-Student Ownership Checks**:
   - `GET /api/sync/events/<event_id>?student_id=...` returns `403` if owned by another student.
   - `POST /api/sync` flags `event_id` owned by another student as a `conflict` without leaking the other student's payload.
   - `POST /api/quiz/submit` rejects cross-student `sync_event_id` replay with `409`.
   - `PUT/PATCH/DELETE /api/notes/<id>` returns `403` for non-owners.
3. **Quiz Answer-Key Protection**: `correct_option` is never returned in `GET /api/lessons/<id>`, `POST /api/quiz/generate`, or `GET /api/quiz/attempts`.
4. **Payload & Rate Protections**: `MAX_CONTENT_LENGTH = 2 MB`, `MAX_SYNC_BATCH_SIZE = 1000`, `AI_RATE_LIMIT_PER_MINUTE = 30`, `QUIZ_RATE_LIMIT_PER_MINUTE = 60`.
5. **Sensitive Data Masking**: Error responses never return stack traces, SQLite file paths, or API secrets; `X-Request-ID` input headers are regex-sanitized (`^[A-Za-z0-9_-]{1,64}$`).
6. **Honest Auth Boundary**: Because VidyaSetu has no student authentication/token layer yet, backup/restore remain CLI-only (`cli/backup_cli.py`) and no fake auth is claimed.
