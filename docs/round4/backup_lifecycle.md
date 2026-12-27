# Managed SQLite Backup Lifecycle & Retention (Round 4.2)

## Overview
`backend/services/managed_backup_service.py` extends VidyaSetu's verified SQLite hot-backup capability into a managed backup lifecycle with persistent metadata tracking, SHA-256 checksum verification, SQLite integrity checks, concurrency locking, and configurable retention policies.

## Database Tables
- `managed_backups`: tracks `backup_id` (unique), `file_name` (unique), `file_size_bytes`, `checksum_sha256`, `schema_version`, `status` (`verified`, `corrupted`, `missing`, `deleted`), `created_at`, `verified_at`, and `deleted_at`. Indexed by `idx_managed_backups_status_created (status, created_at DESC)`.
- `backup_retention_log`: records every dry-run and applied retention evaluation (`retention_run_id`, `backup_id`, `action`, `reason`, `dry_run`, `executed_at`). Indexed by `idx_backup_retention_log_run (retention_run_id, executed_at DESC)`.

## Lifecycle Guarantees
1. **Consistent Hot Backups**: Uses `sqlite3.Connection.backup()` into a `.<backup_id>.tmp` staging file under `_BACKUP_LOCK`, computes SHA-256, runs `PRAGMA integrity_check(1)`, and atomically renames to `<backup_id>.sqlite`. Interrupted `.tmp` files never pollute `managed_backups`.
2. **Path Safety**: `_resolve_safe_backup_path()` validates `backup_id` against `^[A-Za-z0-9][A-Za-z0-9_.-]*$` and ensures resolved paths stay strictly inside `MANAGED_BACKUP_DIR`, blocking directory traversal and arbitrary user-supplied paths.
3. **Retention Policy**: Configurable via `BACKUP_RETENTION_MAX_COUNT` (default `10`, minimum `1`) and `BACKUP_RETENTION_MAX_AGE_DAYS` (default `30`).
   - Dry-run by default (`--dry-run`); deletion requires explicit `--apply`.
   - Never deletes the last remaining `verified` backup.
   - Never deletes backups referenced by an active/in-progress restore in `disaster_restore_log`.
   - Handles missing files safely without aborting the retention pass.

## Protected Flask CLI Commands (`cli/disaster_recovery_cli.py`)
- `flask backup-create`
- `flask backup-list`
- `flask backup-verify --backup-id <id>`
- `flask backup-retention --dry-run`
- `flask backup-retention --apply`
