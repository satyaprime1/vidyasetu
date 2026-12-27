"""Protected Flask CLI commands for API contract and compatibility checks."""

import json
from pathlib import Path
import click
from flask import current_app
from services.api_compatibility import compare_openapi_contracts
from services.api_contract_service import (
    get_default_openapi_path,
    load_openapi_spec,
    validate_flask_against_openapi,
)


def _default_baseline_path():
    return str(Path(get_default_openapi_path()).with_name("openapi.baseline.json"))


def register_contract_commands(application):
    """Register API contract verification and compatibility CLI commands."""

    @application.cli.command("api-contract-check")
    @click.option("--spec", default=None, help="Path to OpenAPI 3.1 JSON file")
    @click.option("--baseline", default=None, help="Path to baseline OpenAPI JSON file")
    def api_contract_check_cmd(spec, baseline):
        """Validate OpenAPI 3.1 spec against Flask routes and baseline compatibility."""
        spec_path = spec or get_default_openapi_path()
        baseline_path = baseline or _default_baseline_path()
        report = validate_flask_against_openapi(current_app, spec_path=spec_path)
        current_spec = load_openapi_spec(spec_path)
        compat = {"compatible": True, "breaking_changes": [], "non_breaking_changes": []}
        if Path(baseline_path).is_file():
            baseline_spec = load_openapi_spec(baseline_path)
            compat = compare_openapi_contracts(baseline_spec, current_spec)

        ok = report["valid"] and compat["compatible"]
        click.echo(json.dumps({"contract": report, "compatibility": compat}, indent=2))
        if not ok:
            raise click.ClickException("API contract or compatibility check failed")

    @application.cli.command("api-contract-report")
    @click.option("--spec", default=None, help="Path to OpenAPI 3.1 JSON file")
    @click.option("--baseline", default=None, help="Path to baseline OpenAPI JSON file")
    def api_contract_report_cmd(spec, baseline):
        """Print a detailed machine-readable API contract and compatibility report."""
        spec_path = spec or get_default_openapi_path()
        baseline_path = baseline or _default_baseline_path()
        report = validate_flask_against_openapi(current_app, spec_path=spec_path)
        current_spec = load_openapi_spec(spec_path)
        compat = None
        if Path(baseline_path).is_file():
            compat = compare_openapi_contracts(load_openapi_spec(baseline_path), current_spec)
        click.echo(json.dumps({"contract": report, "compatibility": compat}, indent=2))
