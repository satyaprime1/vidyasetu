# VidyaSetu Major Contribution — Project Audit

**Developer:** Boga Sai Charan (`BSaicharan1`)  
**Branch:** `saicharan`  
**Date:** 2026-12-27  

## 1. Existing Architecture
- **Framework:** Python / Flask modular blueprint architecture (`backend/app.py`, `backend/routes/__init__.py`).
- **Database:** SQLite (`backend/database.py`) with `db_session` / `db_transaction`, WAL/foreign-key configuration, and `34` verified tables.
- **Security:** Bearer token auth + RBAC + student ownership enforcement (`services/authorization.py`), rate limiting (`services/rate_limiter.py`), request correlation (`X-Request-ID` in `services/observability.py`), and `X-Internal-Service-Key` for internal AI/service consumers.
- **Contract & QA:** OpenAPI 3.1.0 contract verification (`flask api-contract-check`: `96` operations, `0` breaking changes) and `169` passing pytest tests.

## 2. Features Already Implemented & Verified
- Auth, enrollment, sessions, audit logs (`auth_accounts`, `auth_sessions`, `auth_audit_events`).
- Lesson catalog & incremental sync (`lessons`, `lesson_change_log`).
- Progress, quiz, offline sync & batch tracking (`learning_progress`, `quiz_attempts`, `activity_events`, `sync_batches`).
- Integrity audit, recovery, portability, managed backups & disaster restore.
- Learning insights, risk engine, teacher CSV/JSON reports, study plans, study goals, study sessions.
- Round 7: Learner evidence, timeline, reporting, evidence quality/diagnostics, revision scheduler, deterministic plan generator, planning analytics, question bank, assessments, blueprints, attempts, evaluation, results, reviews, and assessment analytics.

## 3. Genuine Missing Capabilities
- **Unified Notification & Event Management:** No `notifications` or `notification_preferences` tables, no read/unread tracking, no duplicate notification prevention, and no event-driven notification generation from overdue revisions, published assessment results, resolved reviews, or sync conflicts.
