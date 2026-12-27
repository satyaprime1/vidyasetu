# Round 8 Security Review

- **Notification Routes:** Enforce `_authorize_student_or_internal` (`401` unauthenticated, `403` cross-student access).
- **Job & Monitoring Routes:** Enforce `@require_admin_or_internal_service()` (`403` for student accounts).
- **SQL & Input Validation:** All queries are parameterized (`?`), `idempotency_key` / `dedup_key` prevent duplicate execution/creation, and `max_attempts` bounds retries (`1..10`).

- **Multimodal Studio:** Draft packages are hidden from students (`403`); `asset_url` rejects traversal/unsafe paths (`..`, `\`, `file://`); `mime_type` and `file_size_bytes` (`<= 50 MB`) are strictly validated; multimodal activities enforce student ownership (`403`).
