"""Protected Flask CLI commands for managed SQLite backups and disaster recovery."""

import json
import click
from flask import current_app
from services.disaster_recovery_service import (
    execute_disaster_restore,
    verify_restore_readiness,
)
from services.managed_backup_service import (
    create_managed_backup,
    list_managed_backups,
    run_backup_retention,
    verify_managed_backup,
)


def register_disaster_recovery_commands(application):
    """Register managed backup lifecycle and disaster recovery CLI commands."""

    @application.cli.command("backup-create")
    def backup_create_cmd():
        """Create a verified managed SQLite backup."""
        res = create_managed_backup(
            current_app.config["DATABASE_PATH"],
            backup_dir=current_app.config.get("MANAGED_BACKUP_DIR"),
        )
        click.echo(json.dumps(res, indent=2))

    @application.cli.command("backup-list")
    def backup_list_cmd():
        """List managed SQLite backups."""
        rows = list_managed_backups(current_app.config["DATABASE_PATH"])
        click.echo(json.dumps({"backups": rows}, indent=2))

    @application.cli.command("backup-verify")
    @click.option("--backup-id", required=True, help="Managed backup ID to verify.")
    def backup_verify_cmd(backup_id):
        """Verify backup file existence, SHA-256 checksum, and SQLite integrity."""
        try:
            res = verify_managed_backup(
                current_app.config["DATABASE_PATH"],
                backup_id,
                backup_dir=current_app.config.get("MANAGED_BACKUP_DIR"),
            )
        except ValueError as exc:
            raise click.ClickException(str(exc)) from exc
        click.echo(json.dumps(res, indent=2))

    @application.cli.command("backup-retention")
    @click.option("--dry-run", "dry_run_flag", is_flag=True, default=False, help="Preview deletions (default).")
    @click.option("--apply", "apply_flag", is_flag=True, default=False, help="Apply retention deletions.")
    def backup_retention_cmd(dry_run_flag, apply_flag):
        """Preview or apply backup retention policy."""
        if dry_run_flag and apply_flag:
            raise click.ClickException("Cannot pass both --dry-run and --apply.")
        res = run_backup_retention(
            current_app.config["DATABASE_PATH"],
            backup_dir=current_app.config.get("MANAGED_BACKUP_DIR"),
            apply=bool(apply_flag),
        )
        click.echo(json.dumps(res, indent=2))

    @application.cli.command("backup-restore-check")
    @click.option("--backup-id", required=True, help="Managed backup ID to check.")
    def backup_restore_check_cmd(backup_id):
        """Non-destructively verify whether a managed backup is ready for restore."""
        try:
            res = verify_restore_readiness(
                current_app.config["DATABASE_PATH"],
                backup_id,
                backup_dir=current_app.config.get("MANAGED_BACKUP_DIR"),
            )
        except ValueError as exc:
            raise click.ClickException(str(exc)) from exc
        click.echo(json.dumps(res, indent=2))

    @application.cli.command("db-backup-restore")
    @click.option("--backup-id", required=True, help="Managed backup ID to restore.")
    @click.option("--confirm", is_flag=True, default=False, help="Explicitly confirm database restore.")
    def db_backup_restore_cmd(backup_id, confirm):
        """Restore SQLite database from a verified managed backup."""
        try:
            res = execute_disaster_restore(
                current_app.config["DATABASE_PATH"],
                backup_id,
                backup_dir=current_app.config.get("MANAGED_BACKUP_DIR"),
                confirm=bool(confirm),
            )
        except ValueError as exc:
            raise click.ClickException(str(exc)) from exc
        click.echo(json.dumps(res, indent=2))
