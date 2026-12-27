# Accessibility Auditor (`accessibility_auditor.py`)

## Purpose
Identifies language and learning-material accessibility barriers without diagnosing disabilities or assuming personal abilities (`diagnoses_disabilities=False`, `assumes_personal_abilities=False`).

## Checks
### Language Accessibility
- Complex wording and high technical terminology density (reusing `analyze_cognitive_load`).
- Missing Telugu explanations.
- Inconsistent Telugu-English scientific terminology (reusing `CURATED_TELUGU_SCIENCE_TERMS` and `evaluate_telugu_english_quality`).
- Incomplete concept definitions.

### Learning Material Accessibility
- Missing textual descriptions/alt-text for diagrams (`has_diagram` / `visual_concept_map` without `diagram_description`).
- Missing structured formatting (headings, bullets, numbered steps) in longer blocks.
- Overly long content sections.
- Insufficient alternative explanations (missing simplified notes, Telugu, or audio narration script).
