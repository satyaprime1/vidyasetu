# Security, Access Control & Identity Operations (VidyaSetu)

## 1. Enrollment Workflow (Safe Historical Student Claiming)
1. An administrator provisions a one-time, expiring enrollment token via protected CLI:
   ```bash
   flask auth-create-enrollment --student-id stu_101 --role student --ttl-hours 24
   ```
2. The token (`secrets.token_urlsafe(32)`) is returned once on stdout; only its SHA-256 `token_hash` is persisted in `auth_enrollment_tokens`.
3. The student calls `POST /api/auth/enroll` with `enrollment_token`, `username`, and `password` (minimum 8 characters).
4. The backend normalizes `username` to lowercase, hashes `password` with Werkzeug PBKDF2-SHA256, creates the `auth_accounts` record using the `student_id` and `role` embedded in the verified token (ignoring any client-supplied `student_id` or `role`), and marks the token `consumed_at`.

## 2. Login, Token Storage, Rotation & Logout
- **Login (`POST /api/auth/login`)**: Verifies credentials without leaking whether a username exists (`"Invalid username or password"`). Tracks `failed_login_attempts` and enforces temporary lockout (`AUTH_MAX_FAILED_LOGINS=5`, `AUTH_LOCKOUT_SECONDS=300`) plus sliding-window rate limiting (`AUTH_LOGIN_RATE_LIMIT_PER_MINUTE=10`).
- **Token Storage**: Raw access (`900s` default TTL) and refresh (`7d` default TTL) tokens are **never** stored in SQLite; only SHA-256 `token_hash` values are persisted in `auth_sessions`.
- **Refresh Rotation (`POST /api/auth/refresh`)**: Atomically revokes the presented refresh token, links `replaced_by`, revokes prior active access tokens in the family, and issues a fresh pair. Reusing a revoked refresh token triggers **replay detection**, revoking the entire `token_family_id` and logging `token_replay_detected`.
- **Logout (`POST /api/auth/logout`)**: Revokes the session family for the presented access or refresh token.

## 3. RBAC & Student Ownership Enforcement
| Endpoint Group | Required Auth | Ownership / Role Rule |
|---|---|---|
| `GET /api/lessons`, `GET /api/lessons/<id>`, `GET /api/sync/lessons/*`, `GET /api/health` | Public | Public catalog and basic liveness |
| `GET /api/health?details=true` | `admin` | Detailed SQLite diagnostics |
| `POST /api/quiz/generate` | `admin` or `X-Internal-Service-Key` | Constant-time `hmac.compare_digest` service key or admin |
| `/api/progress*`, `/api/quiz/submit`, `/api/quiz/attempts`, `/api/recommendations`, `/api/insights`, `/api/notes*`, `/api/sync*`, `/api/assistant` | `student` or `admin` | Students strictly scoped to `g.auth_account["student_id"]`; cross-student requests or batch events return `403` |
| `/api/students/me/export`, `/api/students/me/import/preview`, `/api/students/me/import` | `student` or `admin` | Derived from `g.auth_account["student_id"]`; cross-student packages return `403` |

## 4. Environment Configuration & Production Rules
- `APP_ENV=production` (or `FLASK_ENV=production`): `AUTH_ALLOW_LEGACY_DEV_MODE=true` raises `RuntimeError` at startup.
- `INTERNAL_SERVICE_API_KEY`: environment secret used by trusted internal AI services calling `POST /api/quiz/generate`.
- `AUTH_REQUIRED=true` (default).

## 5. Known Limitations & Non-Implemented Flows
- Email verification and self-service password reset are **not** implemented (enrollment uses admin-provisioned one-time tokens).
- Frontend and Sai Harshini's Gemini client must attach `Authorization: Bearer <access_token>` (and `X-Internal-Service-Key` for internal quiz generation) before end-to-end integration testing can be claimed complete.
