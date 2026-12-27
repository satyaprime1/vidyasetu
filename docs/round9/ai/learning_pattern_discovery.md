# Learning Pattern Discovery & Privacy (`ai/learning_patterns/`)

- `privacy_validator.py` (`validate_cohort_privacy`): Enforces `min_cohort_size` (default `5`) and strips student identifiers before aggregation.
- `cohort_analyzer.py` (`discover_cohort_learning_patterns`): Identifies high-error topics, common misconceptions, and `ConceptGraph` prerequisites while marking every finding `observational_correlation_only=True`.
