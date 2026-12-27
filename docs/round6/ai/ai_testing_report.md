# Round 6 AI Testing Report

**Date:** 2026-12-27  
**Environment:** Python 3.13.9, Windows (`unittest` runner; `pytest` not installed)  
**Gemini Status:** `google-genai` not installed, `GEMINI_API_KEY` unset; live Gemini API calls were not executed (offline and mocked tests only).

## Executed Test Suite

- **Command:** `python -m unittest` across all 23 AI test modules (`test_assistant` through `test_round6_retention_engine` and `test_terminology_and_eval`).
- **Observed Result:** **123 tests ran in 0.112s — 123 passed, 0 failed, 0 skipped.**
- **Note on Backend Tests:** `tests/test_backend_api.py` and `tests/test_backend_sync_db.py` were excluded because `backend/` is not present on branch `Satya`.

## Round 6 Test Coverage (`tests/test_round6_retention_engine.py`)

1. Longitudinal state classification across all 5 states (`newly_learned`, `currently_understood`, `retention_decline`, `requires_reassessment`, `insufficient_evidence`).
2. Forgetting model decay behavior and cold-start guard (`attempts < 2` -> `confidence="low"`, `risk_band="uncertain"`).
3. Spaced-revision scheduler deduplication and suppression of already-pending topics.
4. Prerequisite-aware revision ordering via Round 5 `ConceptGraph` and circular-prerequisite rejection.
5. Active recall quiz generation with `assessment_mode=True` (no pre-submission answer leakage) and post-submission grading.
6. Adaptive revision strategy selection (`ACTIVE_RECALL`, `MISCONCEPTION_CORRECTION`, etc.).
7. Four-stage long-term retention evaluation (`initial` -> `immediate` -> `delayed` -> `retention_evaluation`).
8. Bounded learning priority ranking (`max_actions=3`).
9. Offline-mode enforcement (`GeminiService.generate` patched to fail if called) + Electricity student demo.
10. Chronological evaluation comparing baseline time-only decay vs. adjusted SM-2 decay.
