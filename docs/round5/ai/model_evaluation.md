# Predictive Model Evaluation (`ai/evaluation/prediction_evaluator.py`)

**Dataset Label:** `synthetic_test_data_only` (4 held-out synthetic student profiles; real-world predictive performance has not yet been established).

## Baseline vs. Graph-Aware Predictor
- **Baseline:** Checks direct topic `needs_revision` only (misses downstream risk when a prerequisite is weak).
- **Graph-Aware Predictor:** Propagates prerequisite weakness along `ConceptGraph` edges (`Electric Charge -> Electric Current`, `Force -> Force and Pressure`).
- **Metrics Computed:** Precision, Recall, F1-score, and Confusion Matrix (`tp, fp, tn, fn`), verified in `tests/test_round5_cognitive_engine.py`.
