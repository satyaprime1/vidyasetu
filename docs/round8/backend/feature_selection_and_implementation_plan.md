# Round 8 Feature Selection and Implementation Plan

Selected:
1. **Unified Notification & Event Management** (`services/notification_service.py`, `routes/notifications.py`) — student alerts for overdue revisions, published assessment results, resolved reviews, and sync conflicts.
2. **Background Job & Task Processing + Admin Monitoring** (`services/background_job_service.py`, `routes/jobs.py`) — persistent `background_jobs` queue with idempotency keys, retry limits, stalled-job recovery, and unified `/api/v1/admin/monitoring`.
