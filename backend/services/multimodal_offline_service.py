"""Offline Multimodal Package Manifest and Incremental Sync service."""

from database import db_session
from services.multimodal_asset_service import serialize_asset
from services.multimodal_package_service import MultimodalError, serialize_package


def build_package_manifest(db_path, package_id, *, student_id=None, is_admin=False):
    """Generate an offline-ready manifest with component availability and SHA-256 checksum."""
    with db_session(db_path) as conn:
        pkg = conn.execute("SELECT * FROM multimodal_packages WHERE id = ?;", (package_id,)).fetchone()
        if not pkg:
            raise MultimodalError("Multimodal package not found", 404, "package_not_found")
        if not is_admin:
            if pkg["availability_status"] != "published":
                raise MultimodalError("Multimodal package is not published", 403, "package_unavailable")
            if pkg["student_id"] is not None and pkg["student_id"] != student_id:
                raise MultimodalError("Forbidden: cannot access another student's manifest", 403, "forbidden")

        assets = conn.execute(
            "SELECT * FROM multimodal_assets WHERE package_id = ? AND availability_status = 'available' ORDER BY id ASC;",
            (package_id,),
        ).fetchall()

    pkg_data = serialize_package(pkg)
    asset_list = [serialize_asset(a) for a in assets]
    return {
        "package_id": pkg_data["id"],
        "package_code": pkg_data["package_code"],
        "lesson_id": pkg_data["lesson_id"],
        "version": pkg_data["version"],
        "manifest_checksum": pkg_data["manifest_checksum"],
        "validation_status": pkg_data["validation_status"],
        "components": {
            "has_simplified_notes": bool(pkg_data["simplified_notes"]),
            "has_detailed_explanation": bool(pkg_data["detailed_explanation"]),
            "has_content_en": bool(pkg_data["content_en"]),
            "has_content_te": bool(pkg_data["content_te"]),
            "audio_count": sum(1 for a in asset_list if a["asset_type"] == "audio_explanation"),
            "visual_count": sum(1 for a in asset_list if a["asset_type"] != "audio_explanation"),
            "interactive_activities_count": len(pkg_data["interactive_activities"]),
        },
        "package": pkg_data,
        "assets": asset_list,
    }


def get_incremental_package_updates(
    db_path,
    *,
    since_id=0,
    since_version=0,
    lesson_id=None,
    student_id=None,
    is_admin=False,
    limit=50,
):
    """Return only multimodal packages newer than the client's sync watermark."""
    if since_id < 0 or since_version < 0:
        raise MultimodalError("'since_id' and 'since_version' must be non-negative", 400, "invalid_watermark")

    clauses = ["(id > ? OR version > ?)"]
    params = [since_id, since_version]
    if not is_admin:
        clauses.append("availability_status = 'published'")
        clauses.append("(student_id IS NULL OR student_id = ?)")
        params.append(student_id)
    if lesson_id is not None:
        clauses.append("lesson_id = ?")
        params.append(lesson_id)

    with db_session(db_path) as conn:
        rows = conn.execute(
            f"""
            SELECT * FROM multimodal_packages
            WHERE {' AND '.join(clauses)}
            ORDER BY id ASC
            LIMIT ?;
            """,
            [*params, limit],
        ).fetchall()

    updates = [serialize_package(r) for r in rows]
    latest_id = updates[-1]["id"] if updates else since_id
    return {
        "since_id": since_id,
        "since_version": since_version,
        "latest_id": latest_id,
        "update_count": len(updates),
        "updates": updates,
    }


def verify_package_manifest_checksum(db_path, package_id, client_checksum, *, student_id=None, is_admin=False):
    """Verify an offline client's manifest checksum against the authoritative server checksum."""
    import hmac
    if not isinstance(client_checksum, str) or not client_checksum.strip():
        raise MultimodalError("'manifest_checksum' must be a non-empty string", 400, "invalid_checksum")

    manifest = build_package_manifest(db_path, package_id, student_id=student_id, is_admin=is_admin)
    expected = manifest["manifest_checksum"]
    provided = client_checksum.strip().lower()
    matched = hmac.compare_digest(expected.lower(), provided)
    return {
        "package_id": package_id,
        "version": manifest["version"],
        "checksum_valid": matched,
        "expected_checksum": expected,
    }
