# Round 6 Exam Readiness Demo (Class 8 Science)

**Engine:** `ExamReadinessEngine` (`ai/exam_intelligence/engine.py`, `offline_mode=True`, `gemini_called=False`)

## 1. Normal Student Case (Observed Output)
- **Syllabus Coverage:** `{"Not Started": 5, "In Progress": 0, "Studied": 1, "Requires Revision": 2, "Strongly Understood": 2}`
  - Note: Lesson `PHY_ELEC` was marked completed, yet `Resistance` (0 quiz attempts) was classified `Studied` rather than `Strongly Understood`, and `Electric Current` (dropped from 80% to 40%) was classified `Requires Revision`.
- **Initial Readiness:** `readiness_status="evaluated"`, `readiness_index=42.9`, `readiness_band="early_preparation"`, `confidence="moderate"`.
- **Personalized Mock Exam (`6` questions, `assessment_mode=True`):** Generated without duplicates or answer leakage.
- **Post-Mock Update (`6/6`, `100.0%`):** `updated_readiness` rose to `readiness_index=78.3`, `readiness_band="exam_ready"`.

## 2. Insufficient-Data Case (Observed Output)
- Input: 1 quiz attempt on `Electric Charge`.
- **Observed Readiness:** `readiness_status="insufficient_evidence"`, `readiness_index=None`, `confidence="low"`.
