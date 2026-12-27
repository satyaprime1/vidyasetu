# Unified Learning Evidence Service (`unified_evidence_service.py`)

Aggregates 13 SQLite evidence sources without duplicating source tables:
- 7 core sources from `learner_evidence_service.py`: `lesson_progress`, `quiz_attempt`, `activity_event`, `study_session`, `goal_milestone`, `student_note`, `recommendation_signal`.
- 6 Round 7–11 sources: `assessment_attempt`, `multimodal_activity`, `journey_activity`, `peer_teaching`, `socratic_discussion`, `competency_evidence`.

Supports filtering by `evidence_type`, `source_table`, `verification_status`, `lesson_id`, `subject`, `topic`, `start_date`, `end_date`, `sort_order`, and pagination (`page`, `limit`). Preserves `evidence_id`, `source_module`, `source_table`, `source_id`, and `verification_status` provenance.
