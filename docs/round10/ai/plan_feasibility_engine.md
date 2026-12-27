# Plan Feasibility Engine

Implemented in `ai/learning_strategy/plan_feasibility_auditor.py`:
- `audit_learning_plan_feasibility` checks total workload vs explicit `available_study_minutes` (never invents deadlines or study hours), prerequisite ordering via `ConceptGraph`, duplicate revisions, already-completed steps, and uncovered objectives.
- `optimize_learning_schedule` produces a feasible schedule preserving student goals and returning `changes_explained`.
