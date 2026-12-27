# Offline Multimodal Package Management (`Round 8`)

**Module:** `backend/services/multimodal_offline_service.py`

Provides `build_package_manifest` (package metadata, available assets, component counts, and SHA-256 `manifest_checksum`) and `get_incremental_package_updates` (`since_id`, `since_version`) so offline clients only download new or updated packages.
