# Socratic Discussion Service (`collaboration_service.py`)

- Tables: `socratic_discussions`, `socratic_discussion_participants`, `socratic_discussion_messages`.
- Supports participant-scoped access (`403` for non-participants), `idempotency_key` message deduplication, content length validation (`<= 4000` chars), admin/internal moderation (`visible`, `flagged`, `hidden`), and safe discussion closure (`409` on posts after close).
