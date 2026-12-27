# Multi-Goal Planning

Implemented in `ai/orchestrator/journey_planner.py` (`plan_multi_goal_journey`):

- Prioritizes multiple student goals using student-selected `importance`, knowledge gap bonus (`< 60%`), retention forgetting-risk bonus, prerequisite penalty, and resource availability.
- Detects overlapping/duplicate topic goals in `goal_conflicts`.
- Generates `workload_summary` (`scheduled_today`, `deferred_for_later`) **only** when `daily_study_minutes` is explicitly provided; never fabricates deadlines or study time.
- Preserves `student_controllable=True` and `irreversible_actions_taken=False`.
