# Multimodal Learning Package Service (`Round 8`)

**Module:** `backend/services/multimodal_package_service.py`

Manages versioned AI-generated multimodal learning packages containing `simplified_notes`, `detailed_explanation`, `content_en`, `content_te`, `learning_objectives`, `interactive_activities`, `source_references`, `validation_status`, `availability_status` (`draft`, `published`, `archived`), and SHA-256 `manifest_checksum`. Supports `bump_version=True` while preserving historical versions.
