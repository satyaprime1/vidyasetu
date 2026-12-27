# VidyaSetu Cognitive AI Engine Architecture (`ai/cognitive_engine/`)

**Workflow:** `STUDENT ACTIVITY -> KNOWLEDGE GRAPH -> LEARNER STATE -> GAP PREDICTION -> STRATEGY SELECTION -> INTERVENTION -> OUTCOME EVALUATION`

- `concept_graph.py` — Directed graph (`prerequisite_of`, `depends_on`, `related_to`, `applied_in`, `confused_with`) with cycle prevention, topological learning sequence, and missing-prerequisite detection.
- `learning_gap_predictor.py` — Combines direct mastery + prerequisite performance propagation (`insufficient_data` when `< 2` attempts and no weak prerequisites).
- `teaching_strategy_selector.py` — Independently testable selector across 8 strategies (`SIMPLE_EXPLANATION`, `STEP_BY_STEP_TEACHING`, `REAL_WORLD_EXAMPLE`, `ANALOGY_BASED_EXPLANATION`, `SOCRATIC_QUESTIONING`, `VISUAL_DESCRIPTION`, `TARGETED_PRACTICE`, `REVISION_MODE`).
- `recommendation_explainer.py` — Produces evidence-backed recommendations with `prerequisite_concept`, `supporting_evidence`, `expected_learning_objective`, `recommended_action`, and `teaching_strategy`.
- `intervention_evaluator.py` & `engine.py` (`CognitiveAIEngine`) — Delivers interventions (online or offline) and evaluates pre/post score changes factually.
