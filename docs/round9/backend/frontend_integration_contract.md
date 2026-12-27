# Round 9 Frontend Integration Contract

Nihitha's frontend can expose a student privacy/retention preview via `GET /api/v1/governance/students/<student_id>/preview` with `Authorization: Bearer <token>`. Admin dashboards can consume `/api/v1/integrations/health`, `/api/v1/governance/retention-policy`, and `/api/v1/governance/audit-log`.
