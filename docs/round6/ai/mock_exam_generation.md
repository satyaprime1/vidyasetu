# Mock Exam Generation

See [exam_blueprint_generator.md](file:///c:/Users/yadav/Downloads/vidyasetu/docs/round6/ai/exam_blueprint_generator.md) and `ai/exam_intelligence/mock_exam_generator.py` (`generate_mock_exam`).
- Combines `_LOCAL_RETENTION_RECALL_BANK` and `_OFFLINE_QUIZ_BANK` without duplicate questions.
- Prevents pre-submission answer leakage (`assessment_mode=True`).
