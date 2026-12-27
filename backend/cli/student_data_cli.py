"""Protected Flask CLI commands for student cross-device data portability."""

import json
from pathlib import Path
import click
from flask import current_app
from services.student_data_export import (
    ExportSizeLimitError,
    export_student_portability_package,
)
from services.student_data_import import (
    DuplicatePortabilityPackageError,
    PortabilityValidationError,
    import_student_portability_package,
    preview_student_import,
)


def register_student_portability_commands(application):
    """Register student-export, student-import-preview, and student-import CLI commands."""

    @application.cli.command("student-export")
    @click.option("--student-id", required=True, help="Student ID to export.")
    @click.option("--output", required=True, type=click.Path(), help="Output JSON file path.")
    def student_export_cmd(student_id, output):
        """Export a student's cross-device portable learning package."""
        try:
            package = export_student_portability_package(
                current_app.config["DATABASE_PATH"],
                student_id,
                max_export_bytes=current_app.config.get("MAX_PORTABILITY_EXPORT_BYTES"),
            )
        except (ValueError, ExportSizeLimitError) as exc:
            raise click.ClickException(str(exc)) from exc

        out_path = Path(output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(
            json.dumps(package, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        click.echo(
            json.dumps(
                {
                    "status": "exported",
                    "backup_id": package["backup_id"],
                    "checksum": package["checksum"],
                    "record_counts": package["record_counts"],
                    "output": str(out_path),
                }
            )
        )

    @application.cli.command("student-import-preview")
    @click.option("--input", "input_path", required=True, type=click.Path(exists=True), help="Portability JSON file.")
    @click.option("--student-id", default=None, help="Optional target student ID.")
    def student_import_preview_cmd(input_path, student_id):
        """Preview a cross-device student data import without mutating SQLite."""
        try:
            package = json.loads(Path(input_path).read_text(encoding="utf-8"))
            preview = preview_student_import(
                current_app.config["DATABASE_PATH"],
                package,
                target_student_id=student_id,
            )
        except (
            OSError,
            json.JSONDecodeError,
            PortabilityValidationError,
            DuplicatePortabilityPackageError,
        ) as exc:
            raise click.ClickException(str(exc)) from exc
        click.echo(json.dumps(preview, indent=2))

    @application.cli.command("student-import")
    @click.option("--input", "input_path", required=True, type=click.Path(exists=True), help="Portability JSON file.")
    @click.option("--student-id", default=None, help="Optional target student ID.")
    @click.option("--apply", is_flag=True, default=False, help="Apply import (defaults to dry-run preview).")
    def student_import_cmd(input_path, student_id, apply):
        """Dry-run or apply a cross-device student data import."""
        try:
            package = json.loads(Path(input_path).read_text(encoding="utf-8"))
            result = import_student_portability_package(
                current_app.config["DATABASE_PATH"],
                package,
                target_student_id=student_id,
                apply=bool(apply),
            )
        except (
            OSError,
            json.JSONDecodeError,
            PortabilityValidationError,
            DuplicatePortabilityPackageError,
        ) as exc:
            raise click.ClickException(str(exc)) from exc
        click.echo(json.dumps(result, indent=2))
