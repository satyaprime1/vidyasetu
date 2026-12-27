"""Multimodal Learning Package Management service for Adaptive Multimodal Learning Studio."""

from datetime import datetime, timezone
import hashlib
import json
from database import db_session, db_transaction

VALID_VALIDATION_STATUSES = frozenset({"pending", "validated", "incomplete", "rejected"})
VALID_AVAILABILITY_STATUSES = frozenset({"draft", "published", "archived"})


class MultimodalError(Exception):
    """Domain validation, ownership, or conflict error for multimodal studio."""

    def __init__(self, message, status_code=400, code="multimodal_error"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


def utc_now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def compute_manifest_checksum(payload_dict):
    canonical = json.dumps(payload_dict, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def serialize_package(row):
    return {
        "id": row["id"],
        "package_code": row["package_code"],
        "lesson_id": row["lesson_id"],
        "student_id": row["student_id"],
        "version": row["version"],
        "simplified_notes": row["simplified_notes"],
        "detailed_explanation": row["detailed_explanation"],
        "content_en": row["content_en"],
        "content_te": row["content_te"],
        "learning_objectives": json.loads(row["learning_objectives_json"]) if row["learning_objectives_json"] else [],
        "interactive_activities": json.loads(row["interactive_activities_json"]) if row["interactive_activities_json"] else [],
        "source_references": json.loads(row["source_references_json"]) if row["source_references_json"] else [],
        "validation_status": row["validation_status"],
        "availability_status": row["availability_status"],
        "manifest_checksum": row["manifest_checksum"],
        "created_by": row["created_by"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def _validate_list_field(data, name):
    val = data.get(name)
    if val is None:
        return None
    if not isinstance(val, list):
        raise MultimodalError(f"'{name}' must be a list", 400, "invalid_metadata")
    return json.dumps(val, ensure_ascii=False)


def create_multimodal_package(db_path, data, created_by=None):
    """Create a validated, versioned multimodal learning package."""
    package_code = data.get("package_code")
    lesson_id = data.get("lesson_id")
    if not isinstance(package_code, str) or not package_code.strip():
        raise MultimodalError("'package_code' must be a non-empty string", 400, "invalid_package_code")
    if isinstance(lesson_id, bool) or not isinstance(lesson_id, int) or lesson_id <= 0:
        raise MultimodalError("'lesson_id' must be a positive integer", 400, "invalid_lesson_id")

    version = data.get("version", 1)
    if isinstance(version, bool) or not isinstance(version, int) or version < 1:
        raise MultimodalError("'version' must be a positive integer", 400, "invalid_version")

    val_status = str(data.get("validation_status", "validated")).strip().lower()
    if val_status not in VALID_VALIDATION_STATUSES:
        raise MultimodalError("Invalid 'validation_status'", 400, "invalid_validation_status")

    avail_status = str(data.get("availability_status", "draft")).strip().lower()
    if avail_status not in VALID_AVAILABILITY_STATUSES:
        raise MultimodalError("Invalid 'availability_status'", 400, "invalid_availability_status")

    student_id = data.get("student_id")
    cleaned_student = student_id.strip() if isinstance(student_id, str) and student_id.strip() else None

    obj_json = _validate_list_field(data, "learning_objectives")
    act_json = _validate_list_field(data, "interactive_activities")
    src_json = _validate_list_field(data, "source_references")

    checksum = compute_manifest_checksum(
        {
            "package_code": package_code.strip(),
            "lesson_id": lesson_id,
            "version": version,
            "simplified_notes": data.get("simplified_notes"),
            "detailed_explanation": data.get("detailed_explanation"),
            "content_en": data.get("content_en"),
            "content_te": data.get("content_te"),
            "learning_objectives": data.get("learning_objectives") or [],
            "interactive_activities": data.get("interactive_activities") or [],
            "source_references": data.get("source_references") or [],
        }
    )
    now_iso = utc_now_iso()

    with db_transaction(db_path, immediate=True) as conn:
        lesson = conn.execute("SELECT id FROM lessons WHERE id = ?;", (lesson_id,)).fetchone()
        if not lesson:
            raise MultimodalError("Referenced lesson not found", 404, "lesson_not_found")

        dup = conn.execute(
            "SELECT id FROM multimodal_packages WHERE package_code = ? AND version = ?;",
            (package_code.strip(), version),
        ).fetchone()
        if dup:
            raise MultimodalError(
                f"Package '{package_code.strip()}' version {version} already exists",
                409,
                "duplicate_package_version",
            )

        cur = conn.execute(
            """
            INSERT INTO multimodal_packages (
                package_code, lesson_id, student_id, version,
                simplified_notes, detailed_explanation, content_en, content_te,
                learning_objectives_json, interactive_activities_json, source_references_json,
                validation_status, availability_status, manifest_checksum,
                created_by, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                package_code.strip(),
                lesson_id,
                cleaned_student,
                version,
                data.get("simplified_notes"),
                data.get("detailed_explanation"),
                data.get("content_en"),
                data.get("content_te"),
                obj_json,
                act_json,
                src_json,
                val_status,
                avail_status,
                checksum,
                created_by,
                now_iso,
                now_iso,
            ),
        )
        row = conn.execute("SELECT * FROM multimodal_packages WHERE id = ?;", (cur.lastrowid,)).fetchone()
        return serialize_package(row)


def update_multimodal_package(db_path, package_id, data):
    """Update package metadata/status or create a new version when bump_version=True."""
    if not isinstance(data, dict) or not data:
        raise MultimodalError("Request body must be a non-empty JSON object", 400, "empty_update")
    now_iso = utc_now_iso()

    with db_transaction(db_path, immediate=True) as conn:
        existing = conn.execute("SELECT * FROM multimodal_packages WHERE id = ?;", (package_id,)).fetchone()
        if not existing:
            raise MultimodalError("Multimodal package not found", 404, "package_not_found")

        val_status = existing["validation_status"]
        if "validation_status" in data:
            val_status = str(data["validation_status"]).strip().lower()
            if val_status not in VALID_VALIDATION_STATUSES:
                raise MultimodalError("Invalid 'validation_status'", 400, "invalid_validation_status")

        avail_status = existing["availability_status"]
        if "availability_status" in data:
            avail_status = str(data["availability_status"]).strip().lower()
            if avail_status not in VALID_AVAILABILITY_STATUSES:
                raise MultimodalError("Invalid 'availability_status'", 400, "invalid_availability_status")

        notes = data.get("simplified_notes", existing["simplified_notes"])
        expl = data.get("detailed_explanation", existing["detailed_explanation"])
        c_en = data.get("content_en", existing["content_en"])
        c_te = data.get("content_te", existing["content_te"])
        obj_json = _validate_list_field(data, "learning_objectives") if "learning_objectives" in data else existing["learning_objectives_json"]
        act_json = _validate_list_field(data, "interactive_activities") if "interactive_activities" in data else existing["interactive_activities_json"]
        src_json = _validate_list_field(data, "source_references") if "source_references" in data else existing["source_references_json"]

        if data.get("bump_version"):
            max_ver = conn.execute(
                "SELECT MAX(version) AS mv FROM multimodal_packages WHERE package_code = ?;",
                (existing["package_code"],),
            ).fetchone()["mv"]
            new_ver = int(max_ver) + 1
            checksum = compute_manifest_checksum(
                {
                    "package_code": existing["package_code"],
                    "lesson_id": existing["lesson_id"],
                    "version": new_ver,
                    "simplified_notes": notes,
                    "detailed_explanation": expl,
                    "content_en": c_en,
                    "content_te": c_te,
                    "learning_objectives": json.loads(obj_json) if obj_json else [],
                    "interactive_activities": json.loads(act_json) if act_json else [],
                    "source_references": json.loads(src_json) if src_json else [],
                }
            )
            cur = conn.execute(
                """
                INSERT INTO multimodal_packages (
                    package_code, lesson_id, student_id, version,
                    simplified_notes, detailed_explanation, content_en, content_te,
                    learning_objectives_json, interactive_activities_json, source_references_json,
                    validation_status, availability_status, manifest_checksum,
                    created_by, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    existing["package_code"],
                    existing["lesson_id"],
                    existing["student_id"],
                    new_ver,
                    notes,
                    expl,
                    c_en,
                    c_te,
                    obj_json,
                    act_json,
                    src_json,
                    val_status,
                    avail_status,
                    checksum,
                    existing["created_by"],
                    now_iso,
                    now_iso,
                ),
            )
            row = conn.execute("SELECT * FROM multimodal_packages WHERE id = ?;", (cur.lastrowid,)).fetchone()
            return serialize_package(row)

        checksum = compute_manifest_checksum(
            {
                "package_code": existing["package_code"],
                "lesson_id": existing["lesson_id"],
                "version": existing["version"],
                "simplified_notes": notes,
                "detailed_explanation": expl,
                "content_en": c_en,
                "content_te": c_te,
                "learning_objectives": json.loads(obj_json) if obj_json else [],
                "interactive_activities": json.loads(act_json) if act_json else [],
                "source_references": json.loads(src_json) if src_json else [],
            }
        )
        conn.execute(
            """
            UPDATE multimodal_packages
            SET simplified_notes = ?, detailed_explanation = ?, content_en = ?, content_te = ?,
                learning_objectives_json = ?, interactive_activities_json = ?, source_references_json = ?,
                validation_status = ?, availability_status = ?, manifest_checksum = ?, updated_at = ?
            WHERE id = ?;
            """,
            (
                notes,
                expl,
                c_en,
                c_te,
                obj_json,
                act_json,
                src_json,
                val_status,
                avail_status,
                checksum,
                now_iso,
                package_id,
            ),
        )
        row = conn.execute("SELECT * FROM multimodal_packages WHERE id = ?;", (package_id,)).fetchone()
        return serialize_package(row)


def get_multimodal_package(db_path, package_id, *, student_id=None, is_admin=False):
    with db_session(db_path) as conn:
        row = conn.execute("SELECT * FROM multimodal_packages WHERE id = ?;", (package_id,)).fetchone()
        if not row:
            raise MultimodalError("Multimodal package not found", 404, "package_not_found")
        if not is_admin:
            if row["availability_status"] != "published":
                raise MultimodalError("Multimodal package is not published", 403, "package_unavailable")
            if row["student_id"] is not None and row["student_id"] != student_id:
                raise MultimodalError("Forbidden: cannot access another student's package", 403, "forbidden")
        return serialize_package(row)


def list_multimodal_packages(
    db_path,
    *,
    lesson_id=None,
    student_id=None,
    is_admin=False,
    availability_status=None,
    page=1,
    limit=20,
):
    clauses = []
    params = []
    if not is_admin:
        clauses.append("availability_status = 'published'")
        clauses.append("(student_id IS NULL OR student_id = ?)")
        params.append(student_id)
    elif availability_status:
        st = availability_status.strip().lower()
        if st not in VALID_AVAILABILITY_STATUSES:
            raise MultimodalError("Invalid 'availability_status'", 400, "invalid_availability_status")
        clauses.append("availability_status = ?")
        params.append(st)

    if lesson_id is not None:
        clauses.append("lesson_id = ?")
        params.append(lesson_id)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    offset = (page - 1) * limit
    with db_session(db_path) as conn:
        total = conn.execute(f"SELECT COUNT(*) AS cnt FROM multimodal_packages {where_sql};", params).fetchone()["cnt"]
        rows = conn.execute(
            f"SELECT * FROM multimodal_packages {where_sql} ORDER BY id DESC LIMIT ? OFFSET ?;",
            [*params, limit, offset],
        ).fetchall()

    total_pages = (total + limit - 1) // limit if total > 0 else 0
    return {
        "pagination": {
            "current_page": page,
            "page_size": limit,
            "total_records": total,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_previous": page > 1 and total_pages > 0,
        },
        "packages": [serialize_package(r) for r in rows],
    }


def get_package_versions(db_path, package_code, *, student_id=None, is_admin=False):
    clauses = ["package_code = ?"]
    params = [package_code.strip()]
    if not is_admin:
        clauses.append("availability_status = 'published'")
        clauses.append("(student_id IS NULL OR student_id = ?)")
        params.append(student_id)
    with db_session(db_path) as conn:
        rows = conn.execute(
            f"SELECT * FROM multimodal_packages WHERE {' AND '.join(clauses)} ORDER BY version DESC;",
            params,
        ).fetchall()
    return {
        "package_code": package_code.strip(),
        "version_count": len(rows),
        "versions": [serialize_package(r) for r in rows],
    }


def compare_package_versions(
    db_path,
    package_code,
    from_version,
    to_version,
    *,
    student_id=None,
    is_admin=False,
):
    """Compare two versions of a multimodal package field by field."""
    if not isinstance(package_code, str) or not package_code.strip():
        raise MultimodalError("'package_code' must be a non-empty string", 400, "invalid_package_code")
    if isinstance(from_version, bool) or not isinstance(from_version, int) or from_version < 1:
        raise MultimodalError("'from_version' must be a positive integer", 400, "invalid_version")
    if isinstance(to_version, bool) or not isinstance(to_version, int) or to_version < 1:
        raise MultimodalError("'to_version' must be a positive integer", 400, "invalid_version")

    with db_session(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM multimodal_packages WHERE package_code = ? AND version IN (?, ?);",
            (package_code.strip(), from_version, to_version),
        ).fetchall()

    by_ver = {row["version"]: row for row in rows}
    if from_version not in by_ver or to_version not in by_ver:
        raise MultimodalError(
            f"Requested versions ({from_version}, {to_version}) not found for '{package_code.strip()}'",
            404,
            "version_not_found",
        )

    for v_row in (by_ver[from_version], by_ver[to_version]):
        if not is_admin:
            if v_row["availability_status"] != "published":
                raise MultimodalError("Requested package version is not published", 403, "package_unavailable")
            if v_row["student_id"] is not None and v_row["student_id"] != student_id:
                raise MultimodalError("Forbidden: cannot access another student's package", 403, "forbidden")

    left = serialize_package(by_ver[from_version])
    right = serialize_package(by_ver[to_version])
    compare_fields = (
        "simplified_notes",
        "detailed_explanation",
        "content_en",
        "content_te",
        "learning_objectives",
        "interactive_activities",
        "source_references",
        "validation_status",
        "availability_status",
        "manifest_checksum",
    )
    changed_fields = [f for f in compare_fields if left.get(f) != right.get(f)]
    return {
        "package_code": package_code.strip(),
        "from_version": from_version,
        "to_version": to_version,
        "changed_fields": changed_fields,
        "has_changes": len(changed_fields) > 0,
    }


def get_multimodal_studio_health(db_path):
    """Return aggregate multimodal package completeness and asset availability diagnostics."""
    with db_session(db_path) as conn:
        pkg_rows = conn.execute(
            """
            SELECT availability_status, validation_status, content_en, content_te, simplified_notes
            FROM multimodal_packages;
            """
        ).fetchall()
        asset_rows = conn.execute(
            "SELECT asset_type, availability_status FROM multimodal_assets;"
        ).fetchall()
        act_count = conn.execute("SELECT COUNT(*) AS cnt FROM multimodal_activities;").fetchone()["cnt"]

    by_avail = {"draft": 0, "published": 0, "archived": 0}
    missing_telugu = 0
    missing_notes = 0
    for r in pkg_rows:
        st = r["availability_status"]
        by_avail[st] = by_avail.get(st, 0) + 1
        if not r["content_te"]:
            missing_telugu += 1
        if not r["simplified_notes"]:
            missing_notes += 1

    available_assets = sum(1 for a in asset_rows if a["availability_status"] == "available")
    return {
        "total_packages": len(pkg_rows),
        "packages_by_availability": by_avail,
        "packages_missing_telugu": missing_telugu,
        "packages_missing_simplified_notes": missing_notes,
        "total_assets": len(asset_rows),
        "available_assets": available_assets,
        "total_activities": int(act_count),
    }
