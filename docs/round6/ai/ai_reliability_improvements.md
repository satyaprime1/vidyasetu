# AI Reliability & Offline Exam Intelligence

- **Offline-First Parity:** `ExamReadinessEngine` and `RetentionIntelligenceEngine` execute deterministically with `gemini_called=False` and `offline_mode=True`. Verified via `unittest.mock.patch("ai.gemini_service.GeminiService.generate", side_effect=AssertionError(...))`.
- **No Answer Leakage:** Both `generate_active_recall_set` and `generate_mock_exam` strip `correct_answer` and `explanation` in `assessment_mode=True`.
- **Insufficient-Data Protection:** Both `predict_concept_retention` (`attempts < 2`) and `evaluate_exam_readiness` (`topics_with_evidence < 2` or `total_attempts < 3`) return explicit `uncertain` / `insufficient_evidence` statuses instead of unjustified scores.
