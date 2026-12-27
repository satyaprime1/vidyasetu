# Disaster Recovery & Restore Verification (Round 4.2)

## Overview
`backend/services/disaster_recovery_service.py` provides non-destructive restore readiness verification and atomic, confirmation-gated SQLite disaster recovery backed by `disaster_restore_log`.

## Pre-Restore Verification (`verify_restore_readiness`)
Before any database replacement occurs:
1. Validates `backup_id` and resolves the file strictly inside `MANAGED_BACKUP_DIR`.
2. Verifies the backup file exists, matches its recorded `checksum_sha256`, and passes `PRAGMA integrity_check(1)`.
3. Checks `schema_version` compatibility against `Config.SCHEMA_VERSION`.
4. Logs the verification outcome (`verified`, `failed`, or `rejected`) in `disaster_restore_log`.

## Atomic Disaster Restore (`execute_disaster_restore`)
1. Requires explicit `confirm=True` (`--confirm` on CLI); otherwise raises `ValueError` and records no destructive change.
2. Re-runs `verify_restore_readiness` first.
3. Creates a verified pre-restore snapshot of the current database (`create_managed_backup`) so the prior state is preserved.
4. Copies the verified backup into a temporary staging file in the target directory, verifies `PRAGMA integrity_check(1)` on the staged copy, and atomically replaces the target database using `os.replace()`.
5. Records the `restored` outcome and `pre_restore_backup_id` in `disaster_restore_log`.

## Protected Flask CLI Commands
- `flask backup-restore-check --backup-id <id>`
- `flask db-backup-restore --backup-id <id> --confirm`
  *(Named `db-backup-restore` to avoid colliding with `cli/backup_cli.py`'s student JSON `backup-restore` command.)*
