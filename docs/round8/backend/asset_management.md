# Audio & Visual Asset Metadata Management (`Round 8`)

**Module:** `backend/services/multimodal_asset_service.py`

Validates and stores metadata for `audio_explanation`, `lesson_diagram`, `illustration`, and `visual_material` assets (`ALLOWED_MIME_TYPES`, `MAX_ASSET_BYTES = 52428800`, and `_validate_safe_asset_url` rejecting `..`, `\`, and `file://` paths).
