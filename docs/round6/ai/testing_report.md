# Round 6 Testing Report

**Date:** 2026-12-27  
**Runner:** `python -m unittest` (`pytest` not installed in environment)  
**Gemini Status:** `google-genai` not installed and `GEMINI_API_KEY` unset; live Gemini calls not executed (offline/mocked tests only).

## Observed Results
- **24 AI Test Modules:** **129 tests ran in 0.118s — 129 passed, 0 failed, 0 skipped.**
- Excluded `tests/test_backend_api.py` and `tests/test_backend_sync_db.py` because `backend/` is not on branch `Satya`.
- **Readiness Calibration (`evaluate_readiness_calibration`, synthetic `sample_count=6`):**
  - Coverage-only baseline accuracy: `0.667`
  - Evidence-based readiness accuracy: `1.0`
- **Retention Model Evaluation (`evaluate_retention_models`, synthetic `sample_count=10`):**
  - Time-only baseline: `accuracy=0.600`, `brier_score=0.2135`
  - Adjusted SM-2 decay: `accuracy=1.000`, `brier_score=0.0434`
