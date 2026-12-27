# Collaborative Learning Engine (`ai/collaborative_learning/`)

- `peer_matching.py` (`form_balanced_learning_groups`): Pairs authorized students with complementary demonstrated competencies without exposing private profiles (`private_profiles_exposed=False`) or assigning permanent labels.
- `group_task_generator.py` (`generate_collaborative_task`): Assigns role-based subtasks (`Concept Explainer`, `Experiment & Application Lead`, `Evidence Reviewer`) in Telugu or English.
- `group_evaluator.py` (`evaluate_group_contributions`): Evaluates individual contributions via `evaluate_subjective_answer()` and computes `group_understanding_percent` and `group_missing_concepts`.
