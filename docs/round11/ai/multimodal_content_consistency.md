# Multimodal Content Consistency

Implemented in `ai/curriculum_intelligence/content_consistency_auditor.py` (`audit_multimodal_curriculum_consistency`):
- Evaluates `original_lesson`, `simplified_notes`, `english_explanation`, `telugu_explanation`, `audio_script`, `diagram_description`, `interactive_activity`, `virtual_lab`, `project_guide`, and `assessment_question` against the reference outcome.
- Detects scientific contradictions, missing concept references, and Telugu script/terminology errors.
