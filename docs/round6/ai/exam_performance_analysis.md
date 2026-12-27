# Exam Performance Analysis

**Module:** `ai/exam_intelligence/exam_performance_analyzer.py` (`analyze_mock_exam_performance`)

- Grades submitted answers against `questions_with_answers` and computes:
  - `total_marks_obtained`, `total_marks`, `percentage`
  - `topic_performance`, `question_type_performance` (cognitive categories), `chapter_performance`
  - `strong_chapters` (>= 75%), `weak_chapters` (< 60%)
  - `retention_related_errors` (cross-referenced with `retention_predictions` where `forgetting_risk >= 0.30`)
  - `loss_explanations` detailing each missed question, submitted vs. correct answer, and explanation.
