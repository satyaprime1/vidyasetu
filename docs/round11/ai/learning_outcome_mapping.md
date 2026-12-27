# Learning Outcome Mapping

Implemented in `ai/curriculum_intelligence/outcome_mapper.py` (`map_outcomes_to_resources`):
- Reuses `ConceptGraph` (`ai/cognitive_engine/concept_graph.py`) and `COMPETENCY_DEFINITIONS` (`ai/competency_passport/competency_framework.py`) without duplicating them.
- Maps outcomes to lessons, virtual lab activities, assessment questions, and projects, while flagging `missing_mappings`, `unrelated_resources`, and `uncertain_review_required` matches.
