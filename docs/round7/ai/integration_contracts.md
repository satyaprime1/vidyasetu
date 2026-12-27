# Round 7 Integration Contracts

- **Backend (Boga Sai Charan):** Persist `human_review.review_record` when `needs_human_review=True` and store `subjective_evaluations_to_attempts()` records only after validation approval or teacher review.
- **Frontend (Nihitha):** Render `approved`, `safe_fallback`, `confidence`, and `human_review.review_record` states clearly; display `disclaimer` on automated practice marking.
- **Entrypoints (exported from `ai/__init__.py`):** `TrustValidationPipeline`, `ProviderReliabilityMonitor`, `recover_structured_json`, `evaluate_telugu_english_quality`, `run_round7_benchmarks`, `detect_ai_regressions`.
