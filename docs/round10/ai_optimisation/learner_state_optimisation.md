# Learner State Optimisation

Implemented in `ai/orchestrator/learner_state.py` (`UnifiedLearnerStateEngine`):

- **Observed vs Predicted Separation:** Raw quiz accuracy (`observed.accuracy_percent`) is computed directly from valid attempts even on a single attempt, while `predicted.longitudinal_state` preserves `insufficient_evidence` from `RetentionIntelligenceEngine`.
- **Duplicate & Conflict Prevention:** `_dedupe_exact_records` removes identical quiz/revision payloads; `_dedupe_latest_observations` resolves conflicting lesson progress updates by keeping the latest timestamped record.
- **Outdated Evidence Detection:** Flags topics whose latest evidence timestamp exceeds `stale_after_days` (default 30 days).
- **Student-Isolated State Cache:** SHA-256 input fingerprint keyed by `(student_id, fingerprint)` prevents repeated aggregation and guarantees zero cross-student data leakage.
- **Explainable Summary:** Generates `state_summary` describing tracked topics, completed lessons, misconceptions, forgetting risk, and outdated topics.
