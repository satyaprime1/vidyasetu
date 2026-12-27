# VidyaSetu Previous Work Inventory (Rounds 1–7)

| Feature | Implementation Location | Database Tables | Status |
|---|---|---|---|
| Auth & RBAC | `services/auth_service.py`, `services/authorization.py`, `routes/auth.py` | `auth_accounts`, `auth_enrollment_tokens`, `auth_sessions`, `auth_audit_events` | Complete & tested |
| Lessons & Incremental Sync | `routes/lessons.py`, `routes/lesson_sync.py` | `lessons`, `lesson_change_log` | Complete & tested |
| Offline Sync & Batches | `services/sync_reliability.py`, `services/sync_batch_service.py`, `routes/sync.py` | `activity_events`, `sync_batches` | Complete & tested |
| Integrity, Recovery & Backups | `services/data_integrity.py`, `services/data_recovery.py`, `services/managed_backup_service.py` | `integrity_audits`, `recovery_audit_log`, `managed_backups`, `backup_retention_log`, `disaster_restore_log` | Complete & tested |
| Student Portability | `services/student_data_export.py`, `services/student_data_import.py`, `routes/students.py` | `student_data_imports`, `student_data_import_records` | Complete & tested |
| Insights, Risk & Reports | `services/learning_insights_service.py`, `services/learning_risk_service.py`, `services/learning_reports_service.py` | Uses existing progress/quiz/activity tables | Complete & tested |
| Study Plans, Goals & Revisions | `services/study_planner.py`, `services/learning_goals_service.py`, `services/revision_scheduler_service.py`, `services/study_plan_generator.py`, `services/study_plan_analytics_service.py` | `study_plans`, `study_goals`, `study_sessions`, `learning_goal_milestones`, `learning_goal_history`, `revision_schedule` | Complete & tested |
| Learner Evidence & Timeline | `services/learner_evidence_service.py`, `services/learner_timeline_service.py`, `services/learner_reporting_service.py`, `services/learner_evidence_quality_service.py` | Aggregates existing tables without duplication | Complete & tested |
| Assessment & Question Bank Engine | `services/question_bank_service.py`, `services/assessment_service.py`, `services/assessment_blueprint_service.py`, `services/assessment_attempt_service.py`, `services/answer_evaluation_service.py`, `services/assessment_result_service.py`, `services/assessment_review_service.py`, `services/assessment_analytics_service.py` | `question_bank`, `assessments`, `assessment_questions`, `assessment_attempts`, `assessment_answers`, `assessment_reviews` | Complete & tested |
| **Unified Notification & Event Management** | **None** | **None** | **Missing (Selected)** |
