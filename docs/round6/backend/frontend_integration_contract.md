# Round 6 Frontend Integration Contract (Nihitha)

- **Security Headers**: All responses include `X-Request-ID`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy: no-referrer`; sensitive routes include `Cache-Control: no-store`.
- **Readiness Check**: Poll `GET /api/health/ready` for dependency readiness (`200` `status: "ready"` or `503`).
- **Sync Conflict Review UI**:
  - `GET /api/sync/conflicts?page=1&limit=20` lists unresolved conflicts for the logged-in student.
  - `POST /api/sync/conflicts/<event_id>/resolve` with `{"resolution": "keep_server" | "accept_client" | "dismiss"}` resolves a conflict.
- All Round 1–5 frontend contracts remain 100% backward-compatible.
