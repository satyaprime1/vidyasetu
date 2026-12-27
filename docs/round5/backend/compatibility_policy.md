# API Contract Compatibility & Semantic Versioning Policy

## Semantic Versioning Rules (`backend/services/api_compatibility.py`)
- **MAJOR (`breaking_changes` > 0)**:
  - Removing an existing path or HTTP method.
  - Adding a new `required` query/path parameter or `required` JSON request field.
  - Removing a request or response property, or changing a field/parameter type.
  - Removing an existing response status code.
  - Changing `security` requirements on an existing endpoint.
- **MINOR (`non_breaking_changes` > 0, `breaking_changes` == 0)**:
  - Adding a new endpoint or HTTP method.
  - Adding an optional query parameter or optional request/response field.
  - Adding a new HTTP response status code.
- **PATCH (`breaking_changes` == 0, `non_breaking_changes` == 0)**:
  - Cosmetic documentation edits (`summary`, `description`, examples) — ignored by the compatibility diff so docs updates never trigger false-positive breaking alerts.

## Enforcement Gate
- `flask api-contract-check` and `.github/workflows/backend-contract-check.yml` fail automatically on any route drift or breaking change against `docs/round5/backend/openapi.baseline.json`.
