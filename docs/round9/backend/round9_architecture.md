# Round 9 Architecture

- **Integration Health Service** (`services/integration_health_service.py`): Persists external/AI provider execution events (`success`, `failure`, `timeout`, `recovered`), latency, error categories, and resolution notes.
- **Data Governance Service** (`services/data_governance_service.py`): Manages retention policies (`data_retention_policies`), non-destructive dry-run archival previews per student, and access audit logs (`data_governance_audit`).
- **Blueprint:** `routes/governance.py` (`governance_bp`, `url_prefix="/api/v1"`).
