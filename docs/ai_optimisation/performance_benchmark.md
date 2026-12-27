# Performance & Regression Report (`docs/ai_optimisation/`)

## Observed Unit Test Suite
- **Runner:** `python -m unittest` across **28 AI test modules** (including `tests/test_ai_optimisation_unified.py`).
- **Result:** **150 passed, 0 failed (`0.149s`)**.
- **Environment Notes:** `pytest` and `google-genai` not installed; `GEMINI_API_KEY` unset; `tests/test_backend_api.py` and `tests/test_backend_sync_db.py` excluded because `backend/` is not on branch `Satya`.

## Observed Micro-Benchmarks (50 Calls Each)
| Pipeline | Baseline (ms) | After Optimisation (ms) | Per-Call Avg (ms) |
|---|---|---|---|
| `RetentionIntelligenceEngine.run` | `7.76` | `7.55` | `0.15` |
| `ExamReadinessEngine.evaluate` | `14.79` | `18.01` | `0.36` |
| `UnifiedLearnerIntelligence.build_student_snapshot` | N/A (new) | `22.73` | `0.45` |
