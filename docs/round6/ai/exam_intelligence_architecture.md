# Exam Intelligence Architecture

**Package:** `ai/exam_intelligence/`  
**Orchestrator:** `ExamReadinessEngine` (`ai/exam_intelligence/engine.py`)  
**Mode:** Offline-first (`gemini_called=False`, `source="local_exam_readiness_engine"`)

## Pipeline

`Syllabus (analyze_syllabus)` -> `Longitudinal & Retention Profile (RetentionIntelligenceEngine)` -> `Syllabus Coverage (analyze_syllabus_coverage)` -> `Exam Readiness (evaluate_exam_readiness)` -> `Preparation Plan (generate_preparation_plan)` + `Gap Explanations (explain_readiness_gaps)` -> `Mock Exam (generate_mock_exam)` -> `Performance Analysis (analyze_mock_exam_performance)` -> `Updated Readiness`.

## Reused Round 5 & Round 6 Components

- `ConceptGraph` (`ai/cognitive_engine/concept_graph.py`) for prerequisite mapping.
- `RetentionIntelligenceEngine` (`ai/retention_engine/engine.py`) for longitudinal states, forgetting risks, and spaced-revision schedules.
- `_OFFLINE_QUIZ_BANK` (`ai/quiz_generator.py`) and `_LOCAL_RETENTION_RECALL_BANK` (`ai/retention_engine/active_recall_engine.py`) for local question pools.
