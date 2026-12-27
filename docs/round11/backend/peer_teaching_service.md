# Peer Teaching Service (`collaboration_service.py`)

- Table: `peer_teaching_sessions` with `idempotency_key` deduplication.
- Validates distinct `teacher_student_id` and `learner_student_id`, optional `group_id` and `lesson_id`, participant-only updates (`403` for outsiders), and explicitly sets `proves_mastery: false` so participation is recorded as evidence without claiming automatic competency mastery.
