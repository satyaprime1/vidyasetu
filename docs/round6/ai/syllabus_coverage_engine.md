# Syllabus Coverage Engine

**Modules:** `ai/exam_intelligence/syllabus_analyzer.py`, `ai/exam_intelligence/coverage_engine.py`

- `analyze_syllabus()` normalizes chapters, topics, lesson IDs, difficulty, and `ConceptGraph` prerequisites (defaulting to `DEFAULT_CLASS8_SCIENCE_SYLLABUS` across 4 chapters and 10 topics).
- `analyze_syllabus_coverage()` classifies each topic into:
  - `Not Started`: 0 attempts and lesson not started.
  - `In Progress`: lesson started or 1 attempt without completion.
  - `Studied`: lesson completed or >= 2 attempts, not yet consolidated.
  - `Requires Revision`: longitudinal `retention_decline` / `requires_reassessment`, recent accuracy < 65%, forgetting risk >= 0.45, or weak prerequisites.
  - `Strongly Understood`: `currently_understood`, >= 2 attempts, recent accuracy >= 80%, forgetting risk < 0.30, and healthy prerequisites.
- Lesson completion alone never marks a topic `Strongly Understood`.
