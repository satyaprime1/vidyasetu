# Learning Outcome Transfer Coverage (`outcome_transfer_analyzer.py`)

## Purpose
Extends `assessment_alignment.py` and `outcome_mapper.py` to evaluate whether each learning outcome is supported by valid, non-duplicate activities across all 6 Bloom cognitive levels:
`Remembering`, `Understanding`, `Applying`, `Analysing`, `Evaluating`, `Creating`.

## Quality & Validity Filtering (Not Raw Counting)
- Excludes weak/uncertain resource mappings (`uncertain_review_required=True`) from transfer credit.
- Deduplicates repeated activities/questions using normalized text signatures.
- Flags `recall_only_detected=True` when an outcome only has `Remembering`/`Understanding` resources and zero transfer (`Applying`+) resources.

## Reused Components
- `BLOOM_LEVELS`, `_map_to_bloom` (`ai/curriculum_intelligence/assessment_alignment.py`)
- `ConceptGraph` (`ai/cognitive_engine/concept_graph.py`)
- `SIMULATION_SPECS` (`ai/experiential_learning/simulation_registry.py`)
- `_SAFE_PROJECT_CATALOG` (`ai/project_learning/concept_project_mapper.py`)
