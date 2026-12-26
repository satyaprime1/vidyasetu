# Student Data Portability and Cross-Device Migration Engine (Round 4.1)

## 1. Repository & Database Audit
Inspected `backend/database.py`, `backend/services/backup_service.py`, `backend/services/restore_service.py`, `backend/services/data_integrity.py`, and `backend/services/data_recovery.py`.

### Existing vs. Missing Capabilities
- **Existing (`backup_service.py` / `restore_service.py`)**: Exports/restores raw integer `lesson_id` and `question_id` keys within the same database ID space.
- **Missing Cross-Device Portability**:
  1. Cross-device migration cannot assume auto-increment `lessons.id`, `quiz_attempts.id`, or `quizzes.id` are identical across two VidyaSetu installations; records must map via stable natural keys (`lesson_code`, `sync_event_id`, `event_id`).
  2. Deterministic checksums should cover the canonical student data payload (`student_id` + `data`) while excluding intentionally variable export metadata (`backup_id`, `exported_at`) so identical source data yields identical checksums.
  3. Dedicated `student_data_imports` (`UNIQUE(backup_id)`, `UNIQUE(student_id, package_checksum)`) and `student_data_import_records` tables are needed to prevent repeated imports of the same package at the SQLite constraint level and trace `source_record_id -> target_record_id` mappings.
  4. Configurable export size cap (`MAX_PORTABILITY_EXPORT_BYTES`, default 10 MB).

## 2. Security & Interface Boundary
Because VidyaSetu has no student authentication system yet, public HTTP export/import endpoints (`GET /api/students/<id>/export`, `POST /api/students/<id>/import/preview`, `POST /api/students/<id>/import`) are intentionally withheld. Functionality is exposed via reusable services and protected Flask CLI commands (`flask student-export`, `flask student-import-preview`, `flask student-import`).

## 3. Database Changes
- `student_data_imports (id, backup_id UNIQUE, student_id, package_checksum, imported_at, import_status, imported_count, skipped_count, rejected_count, UNIQUE(student_id, package_checksum))`
- `student_data_import_records (id, import_id FK, source_table, source_record_id, target_record_id, import_action)`

## 4. Benchmark Results (`backend/tests/benchmark_student_portability.py`)
| Records | Export (ms) | Checksum (ms) | Validate (ms) | Import (ms) | Package Size | Export Peak Mem | Import Peak Mem |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 100 | 29.65 | 0.66 | 0.66 | 55.00 | 38.99 KB | 189.9 KB | 72.0 KB |
| 1,000 | 131.05 | 4.67 | 4.45 | 268.26 | 387.04 KB | 1,861.3 KB | 718.8 KB |
| 10,000 | 1,242.21 | 52.46 | 53.91 | 2,507.24 | 3,885.09 KB | 17,655.7 KB | 7,222.7 KB |
