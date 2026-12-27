# Evidence-Based Curriculum Graph (`outcome_mapper.py`, `ConceptGraph`)

Reuses `ai/cognitive_engine/concept_graph.py` (`ConceptGraph`, `build_class8_curriculum_graph`) and `ai/competency_passport/competency_framework.py` (`COMPETENCY_DEFINITIONS`) without creating a duplicate graph database.

- Connects `Subject -> Chapter -> Learning Outcome -> Competency -> Concept -> Lesson -> Activity -> Assessment -> Practical Project`.
- Preserves `source_ref`, `page_ref`, `match_score`, `match_reason`, and `uncertain_review_required` on every mapping.
- Identifies `missing_mappings` and `unrelated_resources`.
