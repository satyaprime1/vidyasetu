# Round 4 Database Changes & Migration Documentation

## Existing Schema Reused
Reused `activity_events` rather than creating a duplicate `sync_events` table, preserving all existing Round 1–3.2 tables (`lessons`, `learning_progress`, `quiz_attempts`, `quiz_responses`, `activity_events`, `notes`, `quizzes`, `quiz_questions`, `lesson_change_log`, `backup_history`).

## Additive Columns Added to `activity_events`
| Column | Type & Default | Purpose |
| :--- | :--- | :--- |
| `payload_hash` | `TEXT` | SHA-256 of canonical `(entity_type, entity_id, payload)` |
| `lifecycle_state` | `TEXT NOT NULL DEFAULT 'processed'` | Durable state (`pending`, `processing`, `processed`, `duplicate`, `retryable`, `rejected`, `conflict`) |
| `processing_attempts` | `INTEGER NOT NULL DEFAULT 0` | Bounded retry attempt counter |
| `received_at` | `TEXT` | UTC ISO-8601 first-seen timestamp |
| `last_attempt_at` | `TEXT` | UTC ISO-8601 most recent attempt timestamp |
| `processed_at` | `TEXT` | UTC ISO-8601 completion timestamp |
| `last_error_code` | `TEXT` | Safe machine-readable error code (e.g., `TRANSIENT_DB_ERROR`, `MAX_RETRIES_EXCEEDED`, `INTERRUPTED_REQUEST`) |

## Index Added
- `idx_activity_events_lifecycle` on `activity_events (student_id, lifecycle_state, processing_attempts)` — created after `_apply_additive_migrations(conn)` in `init_db()`.

## Migration Repeatability & Recovery
- `_apply_additive_migrations(conn)` inspects `PRAGMA table_info(activity_events)` and executes `ALTER TABLE` only for missing columns.
- Existing Round 1–3 records are preserved intact with `lifecycle_state = 'processed'` by default.
- `recover_stuck_processing_events(conn, max_retries)` transitions interrupted `'processing'` rows to `'retryable'` (or `'rejected'` once `max_retries` is reached).
