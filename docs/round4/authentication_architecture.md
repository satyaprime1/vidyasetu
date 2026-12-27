# VidyaSetu Student Authentication, Authorization & Identity Security Architecture

## 1. Audit Summary
Prior to this contribution, VidyaSetu's backend had no user accounts, login sessions, or role-based access control:
- Student-scoped routes (`/api/progress`, `/api/quiz/submit`, `/api/quiz/attempts`, `/api/recommendations`, `/api/sync`, `/api/assistant`, `/api/insights`, `/api/notes`) trusted client-supplied `student_id` values directly.
- `/api/quiz/generate` and `/api/health?details=true` had no caller authentication.
- Student data export/import (`services/student_data_export.py`, `services/student_data_import.py`) was restricted to protected Flask CLI commands (`cli/student_data_cli.py`) because no authenticated student identity existed.
- Existing infrastructure available for reuse: `services/rate_limiter.py` (`SlidingWindowRateLimiter`), `services/validation.py` (`error_response`, `parse_json_body`), `services/observability.py` (`g.request_id`), `werkzeug.security` (`generate_password_hash`, `check_password_hash`), and `database.py` (`db_session`, `db_transaction`, `SCHEMA_STATEMENTS`).

## 2. Database Model (Additive Tables)
Because no `students` table exists (student records are keyed by `student_id TEXT` across `learning_progress`, `quiz_attempts`, `activity_events`, `notes`, `student_data_imports`), we introduce four additive tables without breaking existing historical `student_id` data:
1. `auth_accounts`: `id`, `student_id` (UNIQUE), `username` (UNIQUE normalized lowercase), `password_hash`, `role` (`'student'` | `'admin'`), `is_active`, `failed_login_attempts`, `locked_until`, `created_at`, `updated_at`, `last_login_at`.
2. `auth_enrollment_tokens`: `id`, `token_hash` (UNIQUE SHA-256), `student_id`, `role` (`'student'` | `'admin'`), `expires_at`, `consumed_at`, `created_at`.
3. `auth_sessions`: `id`, `account_id` (FK -> `auth_accounts.id`), `token_hash` (UNIQUE SHA-256), `token_type` (`'access'` | `'refresh'`), `token_family_id`, `issued_at`, `expires_at`, `revoked_at`, `replaced_by`, `last_used_at`.
4. `auth_audit_events`: `id`, `account_id`, `student_id`, `event_type`, `success`, `request_id`, `metadata_json`, `created_at`.

## 3. Token Lifecycle & Security
- Access and refresh tokens are generated with `secrets.token_urlsafe(32)` and **never** stored raw in SQLite — only their SHA-256 hex digests (`token_hash`) are persisted.
- Passwords are hashed using Werkzeug PBKDF2-SHA256 (`generate_password_hash`).
- Refresh tokens rotate atomically inside `db_transaction(..., immediate=True)`: the old refresh token is marked `revoked_at` and linked via `replaced_by`. Reusing an already-revoked refresh token triggers replay detection, revoking the entire `token_family_id` and recording a `token_replay_detected` audit event.
- Logout revokes the active session/family.

## 4. Authorization, RBAC & Ownership Rules
- **Roles**: `student`, `admin`, and internal service callers authenticated via `X-Internal-Service-Key` (`INTERNAL_SERVICE_API_KEY`, verified with `hmac.compare_digest`).
- **Student Ownership**: Student routes derive the authoritative `student_id` from the verified `auth_accounts` session (`g.auth_account`). Supplying a mismatched `student_id` in query/path/JSON body/sync batch returns `403 Forbidden`.
- **Admin & Service Protection**:
  - `GET /api/health?details=true` requires an authenticated `admin` (public `GET /api/health` without `details=true` remains open).
  - `POST /api/quiz/generate` requires either `admin` Bearer token or valid `X-Internal-Service-Key`.
  - Public lesson catalog endpoints (`GET /api/lessons`, `GET /api/lessons/<id>`, `GET /api/sync/lessons/*`) remain public.
- **Portability Integration**: `GET /api/students/me/export`, `POST /api/students/me/import/preview`, and `POST /api/students/me/import` reuse `student_data_export.py` and `student_data_import.py` strictly scoped to the authenticated `student_id`.

## 5. Development vs Production Modes
- `AUTH_REQUIRED=True` by default.
- `AUTH_ALLOW_LEGACY_DEV_MODE` defaults to `False` and is **forbidden** when `APP_ENV == "production"` or `FLASK_ENV == "production"` (startup raises `RuntimeError` if misconfigured).
