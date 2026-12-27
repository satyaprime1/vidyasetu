# Round 6 AI Integration Contracts

All Round 6 capabilities are exported from `ai/__init__.py` and `ai/retention_engine/__init__.py` with zero external dependencies and full offline parity.

## Primary Entrypoint

```python
from ai import RetentionIntelligenceEngine

engine = RetentionIntelligenceEngine()
result = engine.run(
    quiz_attempts=[...],        # from backend quiz_attempts table
    revision_history=[...],     # from backend revision logs
    progress_records=[...],     # from backend learning_progress table
    intervention_history=[...], # optional intervention logs
    existing_pending_topics=[...],
    preferred_language="te",    # "en" | "te" | "bilingual"
    offline_mode=True,
)
```

## Output Contract Summary

- `offline_mode` (`bool`), `gemini_called` (`False`), `source` (`"local_retention_engine"`)
- `longitudinal_profile`: `concept_profiles`, `state_summary`, `base_learner_profile`, `total_concepts_tracked`
- `retention_predictions`: `predictions` (with `retention_probability`, `forgetting_risk`, `risk_band`, `confidence`, `cold_start`, `evidence`), `summary`
- `revision_schedule`: `schedule` (deduplicated, bounded, with `due_date`, `interval_days`, `priority`, `reason`, `learning_objective`, `recommended_activity`)
- `prerequisite_plans`: per-topic `ordered_revision_sequence` and `weak_or_missing_prerequisites`
- `revision_strategies`: per-topic strategy from `REVISION_STRATEGIES`
- `learning_priorities`: bounded `recommended_actions`
- `active_recall_activity`: sanitized `assessment_mode=True` recall questions (answers withheld until submission via `evaluate_active_recall`)
