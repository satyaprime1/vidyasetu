"""Flask CLI commands for VidyaSetu backend administration."""

from cli.backup_cli import register_backup_commands
from cli.integrity_cli import register_integrity_commands

__all__ = ["register_backup_commands", "register_integrity_commands"]
