# Round 8 AI Integration Contract

AI / internal services (Sai Harshini) can use `X-Internal-Service-Key` to:
- Push learning/system notifications via `POST /api/v1/students/<student_id>/notifications/sync` with a deterministic `dedup_key`.
- Enqueue and execute background scans (`notification_sync`, `evidence_quality_scan`, `study_plan_analytics`) via `POST /api/v1/jobs` and `POST /api/v1/jobs/<job_id>/execute`.

- **Multimodal Studio (Satya — AI):** Push AI-generated packages (`POST /api/v1/multimodal/packages`), attach audio/diagram assets (`POST .../assets`), and publish (`PATCH .../packages/<id>`) using `X-Internal-Service-Key`.
