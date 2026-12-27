"""Flask CLI commands for VidyaSetu backend administration."""

from cli.auth_cli import register_auth_commands
from cli.backup_cli import register_backup_commands
from cli.contract_cli import register_contract_commands
from cli.disaster_recovery_cli import register_disaster_recovery_commands
from cli.integrity_cli import register_integrity_commands
from cli.student_data_cli import register_student_portability_commands

__all__ = [
    "register_auth_commands",
    "register_backup_commands",
    "register_contract_commands",
    "register_disaster_recovery_commands",
    "register_integrity_commands",
    "register_student_portability_commands",
]
