"""Protected Flask CLI commands for data integrity auditing and safe recovery."""

import json
import click
from flask import current_app
from services.data_integrity import run_integrity_audit
from services.data_recovery import execute_safe_recovery


def register_integrity_commands(application):
    """Register integrity-audit and integrity-recovery CLI commands."""

    @application.cli.command("integrity-audit")
    @click.option("--json", "as_json", is_flag=True, default=False, help="Output report as JSON.")
    def integrity_audit_cmd(as_json):
        """Run a full SQLite learning data integrity audit."""
        report = run_integrity_audit(current_app.config["DATABASE_PATH"], persist=True)
        if as_json:
            click.echo(json.dumps(report, indent=2))
            return
        click.echo(
            f"Audit {report['audit_id']} | status={report['overall_status']} | "
            f"records_checked={report['total_records_checked']} | "
            f"issues_detected={report['issues_detected']}"
        )

    @application.cli.command("integrity-recovery")
    @click.option("--dry-run", "dry_run_flag", is_flag=True, default=False, help="Preview repairs without modifying DB (default).")
    @click.option("--apply", "apply_flag", is_flag=True, default=False, help="Explicitly apply proven-safe repairs.")
    @click.option("--audit-id", default=None, help="Audit ID to recover from.")
    def integrity_recovery_cmd(dry_run_flag, apply_flag, audit_id):
        """Safely preview or apply deterministic repairs from an integrity audit."""
        if dry_run_flag and apply_flag:
            raise click.ClickException("Cannot pass both --dry-run and --apply.")
        try:
            result = execute_safe_recovery(
                current_app.config["DATABASE_PATH"],
                audit_id=audit_id,
                apply=bool(apply_flag),
            )
        except ValueError as exc:
            raise click.ClickException(str(exc)) from exc
        click.echo(json.dumps(result, indent=2))
