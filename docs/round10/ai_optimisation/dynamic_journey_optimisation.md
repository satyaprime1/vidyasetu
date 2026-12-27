# Dynamic Journey Optimisation

Implemented in `ai/orchestrator/journey_planner.py`:

- **Structured Journeys:** `build_personal_learning_journey` outputs `journey_id`, `student_goal`, `learning_objective`, `target_concept`, `required_concepts`, `required_prerequisites`, `journey_status`, `starting_knowledge_state`, `activities`, `adaptation_rules`, `student_editable=True`, and `goals_modified_without_consent=False`.
- **Duplicate Prevention:** `seen_pairs` prevents duplicate `(action, concept)` steps within a journey.
- **Adaptive Sequencing:** Skips `REVISE_PREVIOUS_TOPIC` for mastered, low-risk prerequisites; `adapt_learning_journey` inserts `REEXPLAIN_CONCEPT` when `latest_score_percent < 60.0` (with `adaptation_explanation`) and removes redundant pending revision when `>= 85.0%`.
- **Completion Validation:** `validate_journey_completion` checks that all steps and `reassessment_required` steps are completed.
