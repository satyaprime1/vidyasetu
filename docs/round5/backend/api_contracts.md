# VidyaSetu Executable API Contracts (Round 5)

## Artifacts
- Machine-readable OpenAPI 3.1.0 specification: `docs/round5/backend/openapi.json`
- Approved compatibility baseline: `docs/round5/backend/openapi.baseline.json`
- Route & schema validator: `backend/services/api_contract_service.py`
- Breaking-change detector: `backend/services/api_compatibility.py`
- CLI commands (`backend/cli/contract_cli.py`):
  - `flask api-contract-check` (exits non-zero on drift or breaking change)
  - `flask api-contract-report`

## Standardized Error Format (`services/validation.py:error_response`)
```json
{
  "status": "error",
  "error_code": "bad_request",
  "message": "Human-readable error summary",
  "request_id": "uuid-hex",
  "details": {}
}
```
Note: `POST /api/assistant` preserves Sai Harshini's `AI_PROVIDER_UNAVAILABLE` payload shape (`status="unavailable"`, `error={"code": "AI_PROVIDER_UNAVAILABLE", "message": ...}`) when no AI provider is registered.

## Contract Validation Benchmarks
Measured via `backend/tests/benchmark_contracts.py` on 29 OpenAPI operations:
- Cold OpenAPI 3.1 parse + structure + route validation: `1.813 ms`
- Warm cached validation (50-run average): `0.698 ms`
- Baseline compatibility diff (50-run average): `0.557 ms`
