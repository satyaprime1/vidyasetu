# Pedagogical Quality Auditor (`pedagogical_quality_auditor.py`)

## Purpose
Evaluates whether educational material is appropriate for its intended student grade and learning level using deterministic, offline-first rules. Assesses **educational material only** (`assesses_material_only=True`, `measures_student_ability=False`).

## Reused Components
- `ConceptGraph` (`ai/cognitive_engine/concept_graph.py`) for prerequisite and progression validation.
- `analyze_cognitive_load` (`ai/curriculum_intelligence/cognitive_load_analyzer.py`) for complexity, terminology density, and concept density.

## Detected Issues
1. `missing_prerequisite_explanation`: Advanced concepts introduced without foundational explanations of prerequisites.
2. `excessive_technical_terminology`: Technical jargon density exceeds grade-calibrated threshold.
3. `inappropriate_example_difficulty`: Examples are more complex than the target concept or introduce unexplained terms.
4. `missing_scaffolding`: Abstract or high-complexity concepts introduced without step-by-step scaffolding or concrete analogies.
5. `abrupt_stage_jump`: Consecutive lessons jump to disconnected concepts without bridging prerequisites.
6. `excessive_information_density`: Too many concepts packed into a short section.

## Outputs
- `pedagogical_quality_report` (per-lesson status: `APPROPRIATE`, `NEEDS_SCAFFOLDING`, `HIGH_COGNITIVE_LOAD`)
- `identified_cognitive_difficulties`
- `missing_prerequisite_concepts`
- `recommended_improvements` (`human_review_required=True`)
- `supporting_source_references`
