# Decision Explainability

Implemented in `ai/orchestrator/conflict_resolver.py` (`build_decision_explanation`):

- Returns `selected_action`, `related_concepts`, `reason`, `student_summary` (English or Telugu), `supporting_evidence`, `evidence_timestamp`, `expected_outcome`, `confidence`, `uncertainty`, and `alternative_action`.
- Avoids exposing internal scoring weights or private student metadata in `student_summary`.
