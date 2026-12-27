# Round 8 Architecture

- **Notifications (`services/notification_service.py`, `routes/notifications.py`):** Event-driven notification generation, `(student_id, dedup_key)` deduplication, preference suppression, quiet hours (`HH:MM`), and read/unread tracking.
- **Background Jobs & Monitoring (`services/background_job_service.py`, `routes/jobs.py`):** Persistent `background_jobs` queue executing `notification_sync`, `evidence_quality_scan`, and `study_plan_analytics`, plus `/api/v1/admin/monitoring` aggregating `database_health`, `sync_batch_service`, `learner_evidence_quality_service`, and `get_job_queue_diagnostics`.
