# Learning Session Analytics (`ai/analytics/session_analyzer.py`)

**Developer:** Satya (AI Development & QA)

## Purpose
Generates an objective, non-speculative summary of a student's completed learning session using only recorded activity data.

## Inputs (`session_data`)
- `concepts_studied`, `questions_asked`, `topics_revised`, `lessons_completed`, `quiz_results`, `mistakes`.

## Outputs
- `topics_covered` (sorted unique topics)
- `questions_asked_count`
- `lessons_completed`
- `concepts_understood` (quiz accuracy `>= 80%`)
- `areas_needing_practice` (quiz accuracy `< 60%` or recorded mistakes)
- `recommended_revision_topics`
- `suggested_next_activity`

## Guardrails
Never infers emotions, intelligence, or personal traits, and never fabricates session metrics.
