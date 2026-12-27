# VidyaSetu Round 5 Backend & API Integration Audit

## 1. Scope & Existing Foundation
Inspected `backend/app.py`, `backend/config.py`, `backend/database.py`, all blueprints in `backend/routes/`, `backend/services/`, `backend/cli/`, `backend/API_CONTRACT.md`, `backend/README.md`, and `.github/workflows/` (no existing GitHub Actions workflows).

## 2. Registered Flask Endpoints (25 Paths / 29 Method Operations)
| Path | Methods | Auth & Ownership | Blueprint |
|---|---|---|---|
| `/api/health` | `GET` | Public (`details=true` requires `admin`) | `health` |
| `/api/auth/enroll` | `POST` | Public (one-time token, rate-limited) | `auth` |
| `/api/auth/login` | `POST` | Public (rate-limited, lockout) | `auth` |
| `/api/auth/refresh` | `POST` | Public (refresh token rotation + replay check) | `auth` |
| `/api/auth/logout` | `POST` | Bearer / refresh token | `auth` |
| `/api/auth/me` | `GET` | Bearer (`student` / `admin`) | `auth` |
| `/api/lessons` | `GET` | Public | `lessons` |
| `/api/lessons/<lesson_id>` | `GET` | Public | `lessons` |
| `/api/sync/lessons/manifest` | `GET` | Public | `lesson_sync` |
| `/api/sync/lessons/changes` | `GET` | Public | `lesson_sync` |
| `/api/progress` | `GET`, `POST` | Bearer + student ownership | `progress` |
| `/api/progress/<student_id>` | `GET` | Bearer + student ownership | `progress` |
| `/api/quiz/generate` | `POST` | `admin` or `X-Internal-Service-Key` | `quiz` |
| `/api/quiz/submit` | `POST` | Bearer + student ownership | `quiz` |
| `/api/quiz/attempts` | `GET` | Bearer + student ownership | `quiz` |
| `/api/recommendations` | `GET` | Bearer + student ownership | `recommendations` |
| `/api/insights` | `GET` | Bearer + student ownership | `insights` |
| `/api/notes` | `GET`, `POST` | Bearer + student ownership | `notes` |
| `/api/notes/<note_id>` | `PUT`, `PATCH`, `DELETE` | Bearer + student ownership | `notes` |
| `/api/sync` | `POST` | Bearer + per-event batch ownership | `sync` |
| `/api/sync/events/<event_id>` | `GET` | Bearer + student ownership | `sync` |
| `/api/assistant` | `POST` | Bearer + student ownership | `assistant` |
| `/api/students/me/export` | `GET` | Bearer (`student` / `admin`) | `students` |
| `/api/students/me/import/preview` | `POST` | Bearer (`student` / `admin`) | `students` |
| `/api/students/me/import` | `POST` | Bearer (`student` / `admin`) | `students` |

## 3. Identified Integration & Reliability Gaps
1. **No Machine-Readable Contract**: Contracts exist only in prose (`backend/API_CONTRACT.md`), with no OpenAPI 3.1 specification or automated route-vs-spec drift check.
2. **No Breaking-Change Compatibility Guard**: Nothing prevents accidental removal of endpoints, methods, required request fields, response keys, or auth weakening.
3. **Error Format Inconsistency**: `services/validation.py:error_response()` emits `status`, `message`, and `request_id`, but lacks a standardized top-level `error_code`, and `routes/health.py` bypasses `error_response()` on 503 responses.
4. **No Automated CI Contract Gate**: `.github/workflows/` has no backend unit + contract + compatibility workflow.
