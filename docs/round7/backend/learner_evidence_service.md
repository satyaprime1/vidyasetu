# Unified Learner Evidence Service (`Round 7`)

**Module:** `backend/services/learner_evidence_service.py`  
**Routes:** `backend/routes/learner_evidence.py` (`learner_evidence_bp`)

## Purpose
Aggregates existing student learning records across SQLite tables into a normalized, traceable, read-only evidence model without duplicating data or modifying other teammates' modules.

## Supported Evidence Types
1. `lesson_progress` (`learning_progress`)
2. `quiz_attempt` (`quiz_attempts` + aggregated `quiz_responses` counts)
3. `activity_event` (`activity_events`)
4. `study_session` (`study_sessions`)
5. `goal_milestone` (`learning_goal_milestones` joined with `study_goals` / `study_plans`)
6. `student_note` (`notes`)
7. `recommendation_signal` (`recommendations_derived` via `generate_student_recommendations`)

## Key Functions
- `list_supported_evidence_types()`
- `validate_evidence_filters(...)`
- `query_learner_evidence(...)`
- `get_learner_evidence_history(...)`
- `get_learner_evidence_summary(...)`
- `get_learner_evidence_by_topic(...)`
