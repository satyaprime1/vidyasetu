# Curriculum Document Engine

Implemented in `ai/curriculum_intelligence/curriculum_parser.py` (`parse_curriculum_document`, `SUPPORTED_FORMATS`):
- Supports `text`, `pdf_text`, `docx_text`, and `structured` inputs; explicitly rejects unsupported formats and unreadable/empty documents.
- Extracts `subject`, `grade`, `academic_year`, `chapters`, `learning_outcomes`, `page_ref`, `source_ref`, duplicate sections, and missing page warnings.
