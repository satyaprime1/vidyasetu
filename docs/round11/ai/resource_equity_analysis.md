# Resource Equity Analysis (`resource_equity_analyzer.py`)

## Purpose
Identifies equipment, cost, safety, and connectivity barriers in activities and projects strictly against **explicitly supplied constraints** (`available_resources`, `unavailable_resources`, `max_budget`, `offline_only`). Never assumes socioeconomic background (`assumes_socioeconomic_background=False`).

## Reused Components
- `validate_project_resources` (`ai/project_learning/resource_validator.py`)
- `validate_project_budget` (`ai/project_learning/budget_validator.py`)
- `audit_project_safety` (`ai/project_learning/project_safety_auditor.py`)
- `SIMULATION_SPECS` (`ai/experiential_learning/simulation_registry.py`)

## Recommendations
- Low-cost household/recycled component substitutes.
- Offline-compatible Virtual Lab simulations (e.g., `ohms_law`, `series_parallel_circuits`).
- Bundled offline notes/diagrams when online URLs or cloud tools are detected in `offline_only=True` mode.
