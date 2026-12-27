"""Multimodal Package Compatibility, Completeness & Admin Discovery service."""

import json
from database import db_session, db_transaction
from services.multimodal_package_service import MultimodalError, serialize_package, utc_now_iso


def validate_package_completeness(db_path, package_id, *, persist_status=False):
    """Evaluate multimodal package completeness across text, bilingual, and asset components."""
    with db_session(db_path) as conn:
        pkg = conn.execute("SELECT * FROM multimodal_packages WHERE id = ?;", (package_id,)).fetchone()
        if not pkg:
            raise MultimodalError("Multimodal package not found", 404, "package_not_found")
        assets = conn.execute(
            "SELECT asset_type, availability_status FROM multimodal_assets WHERE package_id = ?;",
            (package_id,),
        ).fetchall()

    pkg_data = serialize_package(pkg)
    checks = {
        "has_simplified_notes": bool(pkg_data["simplified_notes"] and str(pkg_data["simplified_notes"]).strip()),
        "has_detailed_explanation": bool(pkg_data["detailed_explanation"] and str(pkg_data["detailed_explanation"]).strip()),
        "has_content_en": bool(pkg_data["content_en"] and str(pkg_data["content_en"]).strip()),
        "has_content_te": bool(pkg_data["content_te"] and str(pkg_data["content_te"]).strip()),
        "has_learning_objectives": len(pkg_data["learning_objectives"]) > 0,
        "has_interactive_activities": len(pkg_data["interactive_activities"]) > 0,
        "has_audio_asset": any(
            a["asset_type"] == "audio_explanation" and a["availability_status"] == "available"
            for a in assets
        ),
        "has_visual_asset": any(
            a["asset_type"] != "audio_explanation" and a["availability_status"] == "available"
            for a in assets
        ),
    }

    missing = [name.replace("has_", "") for name, ok in checks.items() if not ok]
    passed = sum(1 for ok in checks.values() if ok)
    score_percent = round((passed / float(len(checks))) * 100.0, 2)
    is_complete = len(missing) == 0
    recommended_status = "validated" if is_complete else "incomplete"

    if persist_status:
        now_iso = utc_now_iso()
        with db_transaction(db_path, immediate=True) as conn:
            conn.execute(
                "UPDATE multimodal_packages SET validation_status = ?, updated_at = ? WHERE id = ?;",
                (recommended_status, now_iso, package_id),
            )

    return {
        "package_id": package_id,
        "package_code": pkg_data["package_code"],
        "version": pkg_data["version"],
        "is_ready_for_publication": is_complete,
        "recommended_validation_status": recommended_status,
        "completeness_score_percent": score_percent,
        "checks": checks,
        "missing_components": missing,
        "persisted": bool(persist_status),
    }


def list_incomplete_packages(db_path, *, page=1, limit=20):
    """List packages missing bilingual content, notes, or available audio/visual assets."""
    offset = (page - 1) * limit
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT p.*,
                   SUM(CASE WHEN a.asset_type = 'audio_explanation' AND a.availability_status = 'available' THEN 1 ELSE 0 END) AS audio_cnt,
                   SUM(CASE WHEN a.asset_type != 'audio_explanation' AND a.availability_status = 'available' THEN 1 ELSE 0 END) AS visual_cnt
            FROM multimodal_packages p
            LEFT JOIN multimodal_assets a ON a.package_id = p.id
            GROUP BY p.id
            HAVING COALESCE(TRIM(p.simplified_notes), '') = ''
                OR COALESCE(TRIM(p.content_en), '') = ''
                OR COALESCE(TRIM(p.content_te), '') = ''
                OR audio_cnt = 0
                OR visual_cnt = 0
            ORDER BY p.id DESC;
            """
        ).fetchall()

    total = len(rows)
    total_pages = (total + limit - 1) // limit if total > 0 else 0
    paged = rows[offset : offset + limit]
    items = []
    for r in paged:
        missing = []
        if not (r["simplified_notes"] or "").strip():
            missing.append("simplified_notes")
        if not (r["content_en"] or "").strip():
            missing.append("content_en")
        if not (r["content_te"] or "").strip():
            missing.append("content_te")
        if (r["audio_cnt"] or 0) == 0:
            missing.append("audio_asset")
        if (r["visual_cnt"] or 0) == 0:
            missing.append("visual_asset")
        items.append(
            {
                "id": r["id"],
                "package_code": r["package_code"],
                "lesson_id": r["lesson_id"],
                "version": r["version"],
                "availability_status": r["availability_status"],
                "validation_status": r["validation_status"],
                "missing_components": missing,
            }
        )

    return {
        "pagination": {
            "current_page": page,
            "page_size": limit,
            "total_records": total,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_previous": page > 1 and total_pages > 0,
        },
        "incomplete_packages": items,
    }
