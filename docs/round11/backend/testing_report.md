# Round 11 Testing Report

- `flask --app app:create_app api-contract-check`: `valid: true`, `182` registered routes / `182` documented operations, `0` breaking changes.
- `pytest tests/test_round11_evidence_verification.py tests/test_round11_evidence_and_collaboration.py tests/test_api_registry.py -q`: `9 passed in 22.94s` (0 failed, 0 skipped).
- `pytest tests -q`: `190 passed in 536.09s` (0 failed, 0 skipped).
- `python benchmarks/benchmark_round11_evidence_collaboration.py`: `recorded_30_competencies=1675.48ms`, `unified_evidence_query=59.30ms`, `skill_passport=39.67ms`.
