# Learning Goals, Milestones & Progress History

## Schema Extensions (`database.py`)
- `study_goals` extended additively with `title`, `deadline`, `status` (`active`, `completed`, `paused`, `overdue`), `completed_at`.
- `learning_goal_milestones`: tracks `goal_id`, `student_id`, `title`, `target_value`, `current_value`, `is_completed`, `completed_at`.
- `learning_goal_history`: immutable audit trail of `goal_created` and `goal_updated` transitions.

## Endpoints (`routes/learning_insights.py`)
- `GET /api/insights/student/<student_id>/goals?status=active|completed|paused|overdue`
- `POST /api/insights/student/<student_id>/goals`
- `PUT /api/insights/goals/<goal_id>`
- `GET /api/insights/goals/<goal_id>/progress`
