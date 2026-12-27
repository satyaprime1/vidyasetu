"""Audio and Visual Asset Metadata Management service for VidyaSetu."""

import re
from database import db_session, db_transaction
from services.multimodal_package_service import MultimodalError, utc_now_iso

VALID_ASSET_TYPES = frozenset({"audio_explanation", "lesson_diagram", "illustration", "visual_material"})
ALLOWED_MIME_TYPES = frozenset(
    {
        "audio/mpeg",
        "audio/wav",
        "audio/ogg",
        "audio/mp4",
        "image/png",
        "image/jpeg",
        "image/svg+xml",
        "image/webp",
    }
)
MAX_ASSET_BYTES = 52428800  # 50 MB
SAFE_ASSET_URL_RE = re.compile(r"^(https?://[A-Za-z0-9._~:/?#\[\]@!$&'()*+,;=%-]+|/assets/[A-Za-z0-9._/-]+)$")


def _validate_safe_asset_url(url):
    if not isinstance(url, str) or not url.strip():
        raise MultimodalError("'asset_url' must be a non-empty string", 400, "invalid_asset_url")
    cleaned = url.strip()
    if ".." in cleaned or "\\" in cleaned or cleaned.lower().startswith("file://"):
        raise MultimodalError("Unsafe 'asset_url' path rejected", 400, "unsafe_asset_url")
    if not SAFE_ASSET_URL_RE.match(cleaned):
        raise MultimodalError(
            "'asset_url' must be an http(s) URL or /assets/... relative path",
            400,
            "unsafe_asset_url",
        )
    return cleaned


def serialize_asset(row):
    return {
        "id": row["id"],
        "package_id": row["package_id"],
        "lesson_id": row["lesson_id"],
        "asset_code": row["asset_code"],
        "asset_type": row["asset_type"],
        "mime_type": row["mime_type"],
        "file_size_bytes": row["file_size_bytes"],
        "asset_url": row["asset_url"],
        "checksum_sha256": row["checksum_sha256"],
        "duration_seconds": row["duration_seconds"],
        "version": row["version"],
        "availability_status": row["availability_status"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def add_package_asset(db_path, package_id, data):
    """Attach validated audio/visual asset metadata to a multimodal package."""
    asset_code = data.get("asset_code")
    asset_type = str(data.get("asset_type", "")).strip().lower()
    mime_type = str(data.get("mime_type", "")).strip().lower()
    size_bytes = data.get("file_size_bytes")

    if not isinstance(asset_code, str) or not asset_code.strip():
        raise MultimodalError("'asset_code' must be a non-empty string", 400, "invalid_asset_code")
    if asset_type not in VALID_ASSET_TYPES:
        raise MultimodalError(
            f"'asset_type' must be one of: {', '.join(sorted(VALID_ASSET_TYPES))}",
            400,
            "invalid_asset_type",
        )
    if mime_type not in ALLOWED_MIME_TYPES:
        raise MultimodalError(
            f"Unsupported 'mime_type': {mime_type}",
            400,
            "unsupported_mime_type",
        )
    if isinstance(size_bytes, bool) or not isinstance(size_bytes, int) or size_bytes < 1 or size_bytes > MAX_ASSET_BYTES:
        raise MultimodalError(
            f"'file_size_bytes' must be between 1 and {MAX_ASSET_BYTES}",
            400,
            "invalid_file_size",
        )

    asset_url = _validate_safe_asset_url(data.get("asset_url"))
    duration = data.get("duration_seconds")
    if duration is not None and (isinstance(duration, bool) or not isinstance(duration, int) or duration < 0):
        raise MultimodalError("'duration_seconds' must be a non-negative integer", 400, "invalid_duration")

    now_iso = utc_now_iso()
    with db_transaction(db_path, immediate=True) as conn:
        pkg = conn.execute("SELECT id, lesson_id FROM multimodal_packages WHERE id = ?;", (package_id,)).fetchone()
        if not pkg:
            raise MultimodalError("Multimodal package not found", 404, "package_not_found")

        dup = conn.execute(
            "SELECT id FROM multimodal_assets WHERE package_id = ? AND asset_code = ?;",
            (package_id, asset_code.strip()),
        ).fetchone()
        if dup:
            raise MultimodalError(
                f"Asset '{asset_code.strip()}' already exists on package {package_id}",
                409,
                "duplicate_asset",
            )

        cur = conn.execute(
            """
            INSERT INTO multimodal_assets (
                package_id, lesson_id, asset_code, asset_type, mime_type,
                file_size_bytes, asset_url, checksum_sha256, duration_seconds,
                version, availability_status, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 'available', ?, ?);
            """,
            (
                package_id,
                pkg["lesson_id"],
                asset_code.strip(),
                asset_type,
                mime_type,
                size_bytes,
                asset_url,
                data.get("checksum_sha256"),
                duration,
                now_iso,
                now_iso,
            ),
        )
        row = conn.execute("SELECT * FROM multimodal_assets WHERE id = ?;", (cur.lastrowid,)).fetchone()
        return serialize_asset(row)


def list_package_assets(db_path, package_id, *, student_id=None, is_admin=False):
    """List authorized audio and visual assets for a multimodal package."""
    with db_session(db_path) as conn:
        pkg = conn.execute("SELECT * FROM multimodal_packages WHERE id = ?;", (package_id,)).fetchone()
        if not pkg:
            raise MultimodalError("Multimodal package not found", 404, "package_not_found")
        if not is_admin:
            if pkg["availability_status"] != "published":
                raise MultimodalError("Multimodal package is not published", 403, "package_unavailable")
            if pkg["student_id"] is not None and pkg["student_id"] != student_id:
                raise MultimodalError("Forbidden: cannot access another student's package assets", 403, "forbidden")
        rows = conn.execute(
            "SELECT * FROM multimodal_assets WHERE package_id = ? ORDER BY id ASC;",
            (package_id,),
        ).fetchall()
    return {
        "package_id": package_id,
        "asset_count": len(rows),
        "assets": [serialize_asset(r) for r in rows],
    }
