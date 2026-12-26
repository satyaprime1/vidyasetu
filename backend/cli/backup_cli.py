"""Protected Flask CLI commands for student data backup, validation, and restore."""

import json
from pathlib import Path
import click
from flask import current_app
from services.backup_service import export_student_backup
from services.restore_service import (
    BackupValidationError,
    restore_student_backup,
    validate_backup_bundle,
)


def register_backup_commands(application):
    """Register backup-export, backup-validate, and backup-restore CLI commands."""

    @application.cli.command("backup-export")
    @click.option("--student-id", required=True, help="Target student ID to export.")
    @click.option("--output", required=True, type=click.Path(), help="Output JSON file path.")
    def backup_export_cmd(student_id, output):
        """Export a student's learning data to a checksummed JSON backup file."""
        bundle = export_student_backup(
            current_app.config["DATABASE_PATH"], student_id
        )
        out_path = Path(output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(
            json.dumps(bundle, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        click.echo(
            json.dumps(
                {
                    "status": "exported",
                    "backup_id": bundle["metadata"]["backup_id"],
                    "checksum": bundle["checksum"],
                    "output": str(out_path),
                }
            )
        )

    @application.cli.command("backup-validate")
    @click.option("--input", "input_path", required=True, type=click.Path(exists=True), help="Backup JSON file.")
    @click.option("--student-id", default=None, help="Optional expected student ID.")
    def backup_validate_cmd(input_path, student_id):
        """Validate a backup file's version, schema, ownership, and SHA-256 checksum."""
        try:
            bundle = json.loads(Path(input_path).read_text(encoding="utf-8"))
            result = validate_backup_bundle(bundle, expected_student_id=student_id)
        except (OSError, json.JSONDecodeError, BackupValidationError) as exc:
            raise click.ClickException(str(exc)) from exc
        click.echo(json.dumps(result))

    @application.cli.command("backup-restore")
    @click.option("--input", "input_path", required=True, type=click.Path(exists=True), help="Backup JSON file.")
    @click.option("--student-id", default=None, help="Optional expected student ID.")
    @click.option("--dry-run", is_flag=True, default=False, help="Preview merge without modifying SQLite.")
    def backup_restore_cmd(input_path, student_id, dry_run):
        """Safely restore a validated backup file into SQLite."""
        try:
            bundle = json.loads(Path(input_path).read_text(encoding="utf-8"))
            result = restore_student_backup(
                current_app.config["DATABASE_PATH"],
                bundle,
                expected_student_id=student_id,
                dry_run=dry_run,
            )
        except (OSError, json.JSONDecodeError, BackupValidationError) as exc:
            raise click.ClickException(str(exc)) from exc
        click.echo(json.dumps(result))
