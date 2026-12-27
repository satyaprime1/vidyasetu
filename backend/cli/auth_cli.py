"""Protected Flask CLI commands for student/admin provisioning and auth auditing."""

import json
import click
from flask import current_app
from services.auth_audit import list_auth_audit_events
from services.auth_service import (
    AuthError,
    create_enrollment_token,
    set_account_active,
)


def register_auth_commands(application):
    """Register protected authentication provisioning CLI commands."""

    @application.cli.command("auth-create-enrollment")
    @click.option("--student-id", required=True, help="Target student identifier")
    @click.option(
        "--role",
        default="student",
        type=click.Choice(["student", "admin"]),
        help="Role granted by the one-time enrollment token",
    )
    @click.option(
        "--ttl-hours",
        default=None,
        type=int,
        help="Token expiration window in hours (defaults to ENROLLMENT_TOKEN_TTL_HOURS)",
    )
    def auth_create_enrollment_cmd(student_id, role, ttl_hours):
        """Provision a one-time enrollment token for a student or admin."""
        db_path = current_app.config.get("DATABASE_PATH")
        eff_ttl = (
            ttl_hours
            if ttl_hours is not None
            else int(current_app.config.get("ENROLLMENT_TOKEN_TTL_HOURS", 24))
        )
        try:
            result = create_enrollment_token(
                db_path, student_id=student_id, role=role, ttl_hours=eff_ttl
            )
        except AuthError as exc:
            raise click.ClickException(exc.message)
        click.echo(json.dumps(result, indent=2))

    @application.cli.command("auth-set-active")
    @click.option("--student-id", default=None, help="Student identifier")
    @click.option("--username", default=None, help="Normalized username")
    @click.option("--active/--inactive", default=True, help="Enable or disable account")
    def auth_set_active_cmd(student_id, username, active):
        """Activate or deactivate an enrolled account and revoke sessions when disabled."""
        db_path = current_app.config.get("DATABASE_PATH")
        try:
            account = set_account_active(
                db_path, student_id=student_id, username=username, is_active=active
            )
        except AuthError as exc:
            raise click.ClickException(exc.message)
        click.echo(json.dumps(account, indent=2))

    @application.cli.command("auth-audit")
    @click.option("--limit", default=50, type=int, help="Maximum audit events to list")
    def auth_audit_cmd(limit):
        """Inspect recent authentication audit events."""
        db_path = current_app.config.get("DATABASE_PATH")
        events = list_auth_audit_events(db_path, limit=limit)
        click.echo(json.dumps(events, indent=2))
