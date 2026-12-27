# Round 11 AI Architecture

Implemented in `ai/curriculum_intelligence/` (`CurriculumIntelligenceEngine` in `engine.py`):
- `curriculum_parser.py` — Extracts subjects, grades, chapters, concepts, and learning outcomes with page/source preservation and unreadable-document rejection.
- `outcome_mapper.py` — Maps outcomes to `ConceptGraph` concepts, `COMPETENCY_DEFINITIONS`, lessons, activities, questions, and projects.
- `coverage_analyzer.py` — Classifies coverage into `FULLY_COVERED`, `PARTIALLY_COVERED`, `NOT_COVERED`, `MISALIGNED`, `DUPLICATED`, `INSUFFICIENT_EVIDENCE`.
- `assessment_alignment.py` — Verifies Bloom cognitive alignment and detects memorisation-only gaps.
- `content_consistency_auditor.py` — Audits cross-format consistency across lessons, notes, Telugu/English, audio, diagrams, labs, projects, and quizzes.
- `curriculum_diff_analyzer.py` — Computes version diffs and affected resource impact reports without deleting old content.
- `improvement_recommender.py` — Generates human-review-gated improvement proposals.
- `multilingual_alignment.py` — Verifies Telugu-English outcome alignment and runs a bilingual benchmark.
