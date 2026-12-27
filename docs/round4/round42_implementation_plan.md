# Round 4.2 Implementation Plan – Managed Backup Lifecycle & Disaster Recovery

**Baseline Commit:** `fb38a74` (`feat(backend): add cross-device student data portability`)

## 1. Repository Audit Summary
- **Existing**: `services/backup_service.py` & `services/restore_service.py` (student-level JSON export/restore), `services/student_data_export.py` & `services/student_data_import.py` (cross-device natural-key portability), `services/data_integrity.py` & `services/data_recovery.py` (`create_verified_snapshot` + logical row repairs).
- **Missing**: Managed whole-database SQLite backup lifecycle (`managed_backups`), retention policies (`backup_retention_log`) with dry-run & last-valid-backup protection, and full disaster-recovery verification + atomic restore (`disaster_restore_log`).

## 2. Planned Architecture
- **Database**: Add `managed_backups`, `backup_retention_log`, and `disaster_restore_log` tables + indexes in `backend/database.py`.
- **Services**: `backend/services/managed_backup_service.py` and `backend/services/disaster_recovery_service.py`.
- **CLI**: `backend/cli/disaster_recovery_cli.py` (`backup-create`, `backup-list`, `backup-verify`, `backup-retention`, `backup-restore-check`, `db-backup-restore`).
- **Tests & Benchmarks**: `backend/tests/test_managed_backup_lifecycle.py`, `backend/tests/test_disaster_recovery.py`, `backend/tests/benchmark_backup_lifecycle.py`.
- **Docs**: `docs/round4/backup_lifecycle.md`, `docs/round4/disaster_recovery.md`, `docs/round4/backup_benchmarks.md`.
