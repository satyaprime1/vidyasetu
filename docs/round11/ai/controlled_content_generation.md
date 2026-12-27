# Controlled Content Generation

Implemented in `ai/curriculum_intelligence/controlled_content_generator.py` (`generate_controlled_curriculum_draft`, `SUPPORTED_DRAFT_TYPES`):
- Drafts `lesson_outline`, `concept_explanation`, `example`, `practice_question`, `practical_activity`, and `telugu_explanation` grounded in verified curriculum outcomes and `ConceptGraph` prerequisites.
- Always marks generated drafts `requires_human_review=True` and `officially_approved=False`.
