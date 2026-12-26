# Learning Data Integrity and Safe Recovery Engine (Round 4)

## 1. Existing Schema & Integrity Risks Audited
Inspected `backend/database.py` (10 existing tables: `lessons`, `learning_progress`, `quiz_attempts`, `quiz_responses`, `activity_events`, `notes`, `quizzes`, `quiz_questions`, `lesson_change_log`, `backup_history`).

Identified integrity risks:
1. **Orphaned / Broken References**: Records created while `PRAGMA foreign_keys` was disabled externally or via legacy imports (`learning_progress`, `quiz_attempts`, `quiz_responses`, `quiz_questions`).
2. **Quiz Score Mismatches**: `quiz_attempts.score` diverging from `SUM(quiz_responses.is_correct)` or incomplete response sets.
3. **Sync Lifecycle Anomalies**: `activity_events` stuck in `lifecycle_state = 'processing'`, missing `payload_hash`, or missing `processed_at`.
4. **Malformed Timestamps**: Unparseable ISO-8601 timestamps in `learning_progress.last_accessed_at`, `activity_events.client_timestamp`, or `quiz_attempts.attempted_at`.

## 2. Severity Definitions
- **`healthy`**: `0` issues detected; `PRAGMA integrity_check` and `PRAGMA foreign_key_check` pass.
- **`warning`**: Non-destructive inconsistencies detected (e.g., missing `payload_hash`, missing `processed_at`, stuck `processing` event, or incomplete quiz responses) without structural DB corruption.
- **`critical`**: `PRAGMA integrity_check` failure, `PRAGMA foreign_key_check` violations, missing required tables/columns, score mismatches, or missing mandatory identifiers.

## 3. Safe Recovery Rules & Authorization
- **Dry-Run by Default**: `execute_safe_recovery(..., apply=False)` previews proposed repairs without mutating SQLite.
- **Deterministic Repairs Only**:
  1. `recalculate_quiz_score` (only when `COUNT(quiz_responses) == total_questions`)
  2. `recover_stuck_processing` (`processing` -> `retryable` or `rejected`)
  3. `backfill_payload_hash` (deterministic SHA-256)
  4. `backfill_processed_at` (from existing `last_attempt_at` / `updated_at` / `created_at`)
- **Ambiguous Issues**: Flagged for manual review (`rejected` in `recovery_audit_log`), never deleting student records or guessing progress.
- **Protected Interface**: Exposed only via Flask CLI (`flask integrity-audit`, `flask integrity-recovery`), never as unauthenticated public HTTP endpoints.

## 4. CLI Usage
```bash
flask integrity-audit
flask integrity-audit --json
flask integrity-recovery --dry-run
flask integrity-recovery --apply --audit-id <audit-id>
```

## 5. Benchmark Results (`backend/tests/benchmark_data_integrity.py`)
| Activity Records | Total Records Checked | Status | Audit Time |
| :--- | :--- | :--- | :--- |
| 100 | 100 | healthy | 40.95 ms |
| 1,000 | 1,000 | healthy | 39.43 ms |
| 10,000 | 10,000 | healthy | 221.23 ms |
