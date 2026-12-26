# Round 4 AI Evaluation & Benchmark Report (`ai/evaluation/`)

**Developer:** Satya (AI Development & QA)

## Evaluation Framework
1. **Multi-Metric Evaluator (`round4_evaluator.py`):** Evaluates structural validity, language consistency, question/lesson relevance, completeness, readability, reference keyword match ratio, and personalisation presence (`context_mode == "lesson_based"` or `adapted`).
2. **Consistency Checker (`consistency_checker.py`):** Compares repeated responses for language stability, success consistency, and core token overlap (`>= 0.4`).
3. **Latency Tracker (`performance_tracker.py`, `assistant.py`):** Records real wall-clock `latency_ms` via `time.perf_counter()`.
4. **Benchmark Runner (`benchmark_runner.py`):** Executes all JSON datasets (`tutor_test_cases.json`, `telugu_test_cases.json`, `quiz_test_cases.json`, `offline_test_cases.json`) and reports actual pass rate and elapsed milliseconds.

## Important Limitation
Automated metrics verify structure, grounding overlap, and language consistency using mocked Gemini responses. **They do not guarantee factual truth**; human review is required for textbook accuracy.
