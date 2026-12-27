# Collaborative Learning Service (`collaboration_service.py`)

- Tables: `learning_groups`, `learning_group_members`, `learning_group_history`.
- Supports group creation (auto-assigns creator as `owner`), active membership checks (`403` for non-members), duplicate membership prevention (`409`), role updates (`owner` only), member removal/leaving, and audit history.
