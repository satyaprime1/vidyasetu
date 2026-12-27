# Decision Conflict Resolution

Implemented in `ai/orchestrator/conflict_resolver.py` (`resolve_recommendation_conflicts`):

- Collects competing recommendations from multiple AI engines, filters by evidence sufficiency (`min_evidence_count`), and abstains (`status="abstained"`, `abstained=True`) when insufficient evidence exists.
- Applies `DEFAULT_ENGINE_PRIORITIES` (`misconception > prerequisite > retention > exam > project > competency > multimodal`), checks prerequisites via `ConceptGraph`, and preserves `alternative_recommendations`.
