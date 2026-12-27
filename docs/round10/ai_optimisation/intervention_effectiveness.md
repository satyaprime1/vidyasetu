# Intervention Effectiveness Intelligence

Implemented in `ai/orchestrator/intervention_intelligence.py` (`evaluate_intervention_effectiveness`, `OUTCOME_CLASSES`):

- **5-Tier Classification:** `EFFECTIVE`, `PARTIALLY_EFFECTIVE`, `NOT_EFFECTIVE`, `INCONCLUSIVE`, `INSUFFICIENT_EVIDENCE`.
- **Comparability Guard:** Refuses to treat different topics or assessment types (e.g., `quiz` vs `mock_exam`) as directly comparable, returning `INCONCLUSIVE`.
- **No False Causation:** Always returns `causation_claimed=False`.
- **Reliability Gate:** Sets `reliable_for_policy_update=True` only for comparable `EFFECTIVE`, `PARTIALLY_EFFECTIVE`, or `NOT_EFFECTIVE` outcomes.
