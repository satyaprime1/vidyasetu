# Integration Contracts (Round 10)

- **Backend (Boga Sai Charan):**
  - `LearningJourneyOrchestrator.orchestrate(...)` consumes approved `progress_records`, `quiz_attempts`, `revision_history`, `mock_exam_history`, `goals`, and `preferences` dicts.
  - `JourneyMemoryManager.export_state()` / `JourneyMemoryManager(initial_state=...)` provides a JSON-serializable contract for persisting journeys, completed/interrupted activities, past recommendations, and intervention outcomes without implementing DB schemas in `ai/`.
- **Frontend (Nihitha):**
  - Consumes `next_best_action`, `learning_journey`, `multi_goal_plan`, `decision_explanation` (`student_summary`, `supporting_evidence`, `confidence`, `uncertainty`, `alternative_action`), and `offline_mode` / `unavailable_modules`.
  - Students can inspect and edit `learning_journey` (`student_editable=True`) and `multi_goal_plan` (`student_controllable=True`).
