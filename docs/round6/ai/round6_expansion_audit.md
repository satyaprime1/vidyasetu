# Round 6 Expansion — Existing System Audit

**Date:** 2026-12-27  
**Branch:** `Satya` (latest commit: `90c8028`, `feat(round6): introduce AI exam readiness and smart preparation engine`)  
**Specification Status:** No official Round 6 specification exists in the repository; expansion targets genuinely missing capabilities identified below.

---

## 1. Capability Classification

| Capability | Classification | Actual Codebase Evidence |
|---|---|---|
| **Exam readiness engine** | **Complete and tested** | `ai/exam_intelligence/engine.py` (`ExamReadinessEngine`) |
| **Syllabus coverage analyser** | **Complete and tested** | `ai/exam_intelligence/syllabus_analyzer.py`, `coverage_engine.py` |
| **Mock examination generator** | **Complete and tested** | `ai/exam_intelligence/mock_exam_generator.py` |
| **Question bank** | **Complete and tested** | `ai/quiz_generator.py` (`_OFFLINE_QUIZ_BANK`), `ai/retention_engine/active_recall_engine.py` (`_LOCAL_RETENTION_RECALL_BANK`), `ai/exam_intelligence/exam_question_selector.py` |
| **Answer evaluation** | **Partially implemented** | MCQ grading exists (`evaluate_active_recall`, `analyze_mock_exam_performance`), but **subjective / short-answer rubric & key-concept evaluation** is **Missing**. |
| **Handwritten answer processing** | **Missing** | No OCR/handwriting normalization module exists. Raw image-to-text OCR requires an external vision/OCR service; offline AI can normalize and evaluate OCR-extracted text. |
| **Question paper parsing** | **Missing** | No parser exists to extract structured questions, marks, options, and sections from raw question paper text. |
| **Topic and difficulty classification** | **Partially implemented** | `exam_question_selector.py` infers cognitive categories on bank items, but no dedicated classifier maps arbitrary parsed questions to syllabus topics and difficulty levels. |
| **Knowledge retention engine** | **Complete and tested** | `ai/retention_engine/` (`RetentionIntelligenceEngine`) |
| **Personalised revision scheduler** | **Complete and tested** | `ai/retention_engine/revision_scheduler.py` |
| **Learner confidence tracking** | **Missing** | No module tracks student self-assessed confidence vs. actual accuracy to detect overconfident blind spots or underconfidence. |
| **AI evaluation framework** | **Complete and tested** | `ai/evaluation/`, `ai/retention_engine/evaluation.py`, `ai/exam_intelligence/evaluation.py` |

---

## 2. Expansion Scope (`ai/assessment_intelligence/`)

To close the genuinely missing gaps without duplicating existing modules:
1. **`question_paper_parser.py`**: Parse raw question paper text into structured questions, marks, and options, and classify each item by syllabus topic, difficulty, and cognitive category (reusing `DEFAULT_CLASS8_SCIENCE_SYLLABUS` and `_infer_cognitive_category`).
2. **`subjective_answer_evaluator.py`**: Evaluate descriptive/short-answer responses (including OCR-extracted text from handwritten answers) using key-concept matching, partial credit, and missing-concept feedback offline-first.
3. **`confidence_calibration.py`**: Track student self-assessed confidence against actual accuracy to detect `overconfident` blind spots, `underconfident` topics, and `well_calibrated` mastery.
4. **`engine.py`**: `AssessmentIntelligenceEngine` integrating these three components with `ExamReadinessEngine` and `RetentionIntelligenceEngine`.
