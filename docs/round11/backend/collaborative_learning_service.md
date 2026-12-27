# Collaborative Learning Service (`collaboration_service.py`)

- Tables: `learning_groups`, `learning_group_members`, `learning_group_history`.
- Supports group creation (auto-assigns creator as `owner`), active membership checks (`403` for non-members), duplicate membership prevention (`409`), role updates (`owner` only), member removal/leaving, lifecycle transitions (`active`, `archived`, `closed` via `PATCH /api/v1/learning-groups/<group_id>/status`), and audit history.
- Enforces `status == 'active'` before adding members, creating peer teaching sessions, or creating discussions (`409 Conflict` for closed/archived groups).
- Provides `GET /api/v1/learning-groups/<group_id>/activity-summary` for authorised group members, admins, and internal services.
- Supports dynamic participant addition to open Socratic discussions (`POST /api/v1/socratic-discussions/<discussion_id>/participants`).
