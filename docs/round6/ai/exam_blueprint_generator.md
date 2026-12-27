# Exam Blueprint & Mock Exam Generation

**Modules:** `ai/exam_intelligence/exam_blueprint.py`, `ai/exam_intelligence/exam_question_selector.py`, `ai/exam_intelligence/mock_exam_generator.py`

- `generate_exam_blueprint()` produces configurable chapter-balanced allocations and cognitive-category distributions (`Remembering`, `Understanding`, `Applying`, `Analysing`, `Problem-solving`). Non-official blueprints are labelled `blueprint_type="suggested_practice_format"`.
- `select_exam_questions()` deduplicates by normalized question text, validates 4-option structure and answer membership, and prioritizes syllabus-aligned weak topics in `personalized` mode.
- `generate_mock_exam()` supports `general` and `personalized` modes and strips `correct_answer` and `explanation` when `assessment_mode=True`.
