# Frontend Integration Guide — Learning Insights & Early-Warning APIs (Nihitha)

- Attach `Authorization: Bearer <access_token>` to all `/api/insights/*` requests.
- **Student Dashboard**: Call `GET /api/insights/student/<student_id>` for completion rate, 7-day vs previous 7-day comparison, incomplete lessons, and paginated activity.
- **Trend Charts**: Call `GET /api/insights/student/<student_id>/trends?days=30` for `quiz_trends` and `activity_trends`.
- **Topic Mastery Badges**: Call `GET /api/insights/student/<student_id>/topics` for `strengths` and `weaknesses`.
- **Early-Warning Banner**: Call `GET /api/insights/student/<student_id>/risk`. When `insufficient_data` is `true`, avoid alarming UI warnings.
- **Teacher/Admin Cohort View**: Only available when logged in with `role == "admin"` (`403` for students). Use `GET /api/insights/overview` and `GET /api/insights/overview/report?format=csv` for CSV download.
