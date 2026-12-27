# Round 9 API Documentation (`131` Total OpenAPI Operations)

- `POST /api/v1/integrations/events` — Record integration event idempotently (`event_id`).
- `GET /api/v1/integrations/events` — List paginated events (`provider_name`, `status`).
- `GET /api/v1/integrations/health` — Provider-level success rate, unresolved failures, and avg latency.
- `PATCH /api/v1/integrations/events/<event_row_id>/resolve` — Mark failure/timeout resolved.
- `GET` / `PUT /api/v1/governance/retention-policy` — Retrieve/update retention policy (admin).
- `GET /api/v1/governance/students/<student_id>/preview` — Non-destructive dry-run governance preview.
- `GET /api/v1/governance/audit-log` — Paginated governance audit log (admin).
- `POST /api/v1/multimodal/packages/<package_id>/validate` (`persist_status` boolean)
- `GET /api/v1/multimodal/packages/incomplete` (`page`, `limit`)
