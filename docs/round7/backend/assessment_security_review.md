# Round 7 Assessment Security Review

1. **Answer-Key Protection:** `serialize_question(..., include_answer_key=False)` and `_serialize_snapshot_question(..., include_answer_key=False)` strip `correct_answer` and `explanation` on all student-facing endpoints.
2. **RBAC & Ownership:** Question creation/editing, assessment creation/publishing, result publishing, and review resolution require `admin` role (`403` for students). Attempt start, answer save, submit, result view, and review request enforce `resolve_authorized_student_id`.
3. **Unpublished Result Protection:** `get_attempt_result` returns `403` (`result_unpublished`) to students until an admin explicitly publishes the evaluated result.
4. **Published Paper Integrity:** `assessment_questions.question_snapshot_json` isolates published papers from subsequent question-bank edits.
5. **Offline & Post-Submit Immutability:** `save_attempt_answers` rejects edits to non-`in_progress` attempts (`409 Conflict`).
