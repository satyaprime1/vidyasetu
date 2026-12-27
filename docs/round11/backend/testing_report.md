# Round 11 Testing Report

- `flask --app app:create_app api-contract-check`: `valid: true`, `188` registered routes / `188` documented operations, `0` breaking changes.
- `pytest tests/test_round11_evidence_export_and_history.py tests/test_round11_collaboration_lifecycle.py tests/test_round11_evidence_and_collaboration.py tests/test_round11_evidence_verification.py tests/test_api_registry.py -q`: `13 passed in 33.68s` (0 failed, 0 skipped).
- `python benchmarks/benchmark_round11_evidence_collaboration.py`: `recorded_30_competencies=1675.48ms`, `unified_evidence_query=59.30ms`, `skill_passport=39.67ms`.
