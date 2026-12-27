# Curriculum Understanding Engine

Implemented in `ai/curriculum_intelligence/curriculum_parser.py` (`parse_curriculum_document`):
- Supports structured dictionary syllabi and plain/PDF-extracted text with `[Page N]` markers.
- Rejects empty or unreadable documents (`ok=False`), detects missing page numbers, duplicate sections, terminology variations, and ambiguous short outcomes.
- Preserves `source_ref`, `page_ref`, `version`, `version_hash`, and `is_official` flags without inventing official standards.
