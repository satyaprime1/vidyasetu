# AI Model Drift & Regression Monitor

Implemented in `ai/model_monitoring/drift_monitor.py` (`evaluate_model_drift_and_regression`):
- Reuses `evaluate_telugu_english_quality` and `detect_ai_regressions` from `ai/quality_engine/`.
- Monitors factual key-term accuracy, structured validity rate, Telugu terminology quality, retrieval relevance, marking consistency, latency, and token usage (`length_bias_ignored=True`).
