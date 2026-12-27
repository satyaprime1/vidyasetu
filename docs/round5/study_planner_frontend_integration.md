# Study Planner Frontend Integration Guide (Nihitha)

All endpoints require `Authorization: Bearer <access_token>`. Students can only access their own plans, sessions, goals, and analytics (`403 Forbidden` otherwise).

## 1. Create Study Plan (`POST /api/study-plans`)
```json
{
  "title": "Class 8 Term Prep",
  "description": "Science and Mathematics revision",
  "start_date": "2026-02-01",
  "end_date": "2026-02-28",
  "target_lessons": 10,
  "target_study_minutes": 300,
  "goals": {
    "daily_lesson_target": 1,
    "weekly_lesson_target": 5,
    "daily_study_minutes": 30,
    "weekly_study_minutes": 180,
    "target_quiz_score": 80
  }
}
```

## 2. Retrieve Plans (`GET /api/students/<student_id>/study-plans`)
Optional query: `?status=active|paused|completed|archived`.

## 3. Add Session (`POST /api/study-plans/<plan_id>/sessions`)
```json
{
  "lesson_id": 1,
  "subject_or_topic": "Algebra",
  "scheduled_date": "2026-02-10",
  "start_time": "09:00",
  "planned_duration_minutes": 45
}
```
Overlapping active sessions return `409 Conflict` (`error_code: "session_overlap"`).

## 4. Reschedule / Update Session (`PATCH /api/study-sessions/<session_id>`)
Accepts `scheduled_date`, `start_time`, `planned_duration_minutes`, or `status` (`scheduled` | `skipped` | `cancelled`).

## 5. Execute Session Lifecycle
- `POST /api/study-sessions/<session_id>/start`
- `POST /api/study-sessions/<session_id>/pause`
- `POST /api/study-sessions/<session_id>/resume`
- `POST /api/study-sessions/<session_id>/complete`
*Note: Completing a study session records verified `actual_study_minutes` but does **not** automatically mark the lesson completed in `/api/progress`.*

## 6. Goal Dashboard & Upcoming Reminders
- `GET /api/students/<student_id>/study-goals`
- `GET /api/students/<student_id>/study-planner/upcoming` — returns `today_sessions`, `upcoming_sessions`, `overdue_sessions`, `weekly_schedule`, and `reminders` (`reminder_at` UTC ISO-8601 timestamps for local frontend notifications).
- `GET /api/students/<student_id>/study-planner/overview` — combined plans, schedule, and analytics (`current_study_streak_days`, `longest_study_streak_days`, `study_plan_adherence_percent`, `subject_wise_summary`, `adaptive_adjustments`).
