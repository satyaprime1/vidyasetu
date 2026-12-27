# Round 7 Assessment Engine Architecture

Modular service architecture built without duplicating Round 2–6 `quiz_service.py`:
- `services/question_bank_service.py`: Versioned question bank (`mcq`, `multiple_choice`, `true_false`, `short_answer`, `descriptive`).
- `services/assessment_blueprint_service.py`: Validates difficulty/type distributions against available questions before creating an assessment.
- `services/assessment_service.py`: Manages `draft` -> `published` -> `active` -> `closed` -> `archived` lifecycle and snapshots `assessment_questions` so bank edits never mutate published papers.
- `services/assessment_attempt_service.py`: Enforces availability windows, attempt limits, idempotent `sync_event_id` attempt/answer sync, and post-submit immutability (`409`).
- `services/answer_evaluation_service.py`: Auto-grades objective answers, leaves subjective answers `pending_evaluation` (`NULL` marks, never `0`), and provides a validated manual/AI evaluation contract.
- `services/assessment_result_service.py`: Publishes evaluated results and hides unpublished results from students.
- `services/assessment_review_service.py`: Auditable student review requests and staff mark corrections (`previous_marks` -> `revised_marks`).
- `services/assessment_analytics_service.py`: Aggregate participation, submission, pending evaluation, and average score metrics.
