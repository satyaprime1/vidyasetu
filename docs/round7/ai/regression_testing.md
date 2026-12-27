# Regression Testing (`ai/quality_engine/regression_evaluator.py`)

- `detect_ai_regressions(current_metrics, baseline_metrics, tolerance=0.02)` flags any dropped boolean checks or numeric metric drops below baseline.
- **Full AI Test Suite (`python -m unittest` across 26 AI test modules):** **140 passed, 0 failed (`0.126s`)**.
  - *Note:* `pytest` and `google-genai` are not installed; `GEMINI_API_KEY` is unset; `tests/test_backend_api.py` and `tests/test_backend_sync_db.py` were excluded because `backend/` is not on branch `Satya`.
