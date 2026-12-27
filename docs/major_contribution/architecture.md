# Unified Notification & Event Management — Architecture

- **Service:** `backend/services/notification_service.py`
- **Routes:** `backend/routes/notifications.py` (`notifications_bp`, `url_prefix="/api/v1/students"`)
- **Database:** `notifications` and `notification_preferences` tables in `backend/database.py`
- **Event Sources:** `revision_schedule` (`revision_due`), `assessment_attempts` (`assessment_published`), `assessment_reviews` (`review_resolved`), and `activity_events` (`sync_conflict`).
