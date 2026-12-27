# Learning Pattern Data Contract

- Endpoint: `GET /api/v1/students/<student_id>/learning-patterns/evidence`
- Returns `data_contract: "learning_pattern_discovery_v1"` with paginated multi-source evidence from `query_unified_learning_evidence(...)` (`include_recommendations=False`), supporting `start_date`, `end_date`, `subject`, `page`, and `limit`.
