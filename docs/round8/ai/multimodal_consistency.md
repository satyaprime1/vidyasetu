# Multimodal Content Consistency Auditor (`ai/multimodal_quality/`)

- `diagram_validator.py`: `validate_diagram_spec()` checks node presence, edge endpoint validity, and accessible `text_alternative`.
- `content_consistency_checker.py`: `audit_multimodal_package_consistency()` verifies simplified, detailed, bilingual, audio narration, diagram, and interactive activity outputs directly against `original_lesson_content`.
