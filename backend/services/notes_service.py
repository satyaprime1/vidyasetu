"""Service layer for Student Bilingual Study Notes."""

import math
import uuid


def list_student_notes(
    conn, student_id, lesson_id=None, language=None, page=1, limit=20
):
    """Return paginated student notes with optional lesson and language filters."""
    where_clauses = ["n.student_id = ?"]
    params = [student_id]

    if lesson_id is not None:
        where_clauses.append("n.lesson_id = ?")
        params.append(lesson_id)
    if language is not None:
        where_clauses.append("n.language = ?")
        params.append(language)

    where_sql = " AND ".join(where_clauses)
    offset = (page - 1) * limit

    total_notes = conn.execute(
        f"SELECT COUNT(*) AS cnt FROM notes n WHERE {where_sql};",
        params,
    ).fetchone()["cnt"]

    rows = conn.execute(
        f"""
        SELECT
            n.id,
            n.student_id,
            n.lesson_id,
            l.title AS lesson_title,
            n.title,
            n.body,
            n.language,
            n.sync_event_id,
            n.created_at,
            n.updated_at
        FROM notes n
        LEFT JOIN lessons l ON l.id = n.lesson_id
        WHERE {where_sql}
        ORDER BY n.updated_at DESC, n.id DESC
        LIMIT ? OFFSET ?;
        """,
        [*params, limit, offset],
    ).fetchall()

    notes = [
        {
            "id": r["id"],
            "student_id": r["student_id"],
            "lesson_id": r["lesson_id"],
            "lesson_title": r["lesson_title"],
            "title": r["title"],
            "body": r["body"],
            "language": r["language"],
            "sync_event_id": r["sync_event_id"],
            "created_at": r["created_at"],
            "updated_at": r["updated_at"],
        }
        for r in rows
    ]

    total_pages = math.ceil(total_notes / limit) if total_notes > 0 else 0

    return {
        "notes": notes,
        "pagination": {
            "current_page": page,
            "page_size": limit,
            "total_notes": total_notes,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_previous": page > 1 and total_pages > 0,
        },
    }


def create_student_note(
    conn, student_id, title, body, language="en", lesson_id=None, sync_event_id=None
):
    """Create a note idempotently by sync_event_id, verifying optional lesson_id."""
    if lesson_id is not None:
        lesson_exists = conn.execute(
            "SELECT 1 FROM lessons WHERE id = ?;", (lesson_id,)
        ).fetchone()
        if lesson_exists is None:
            return None, "not_found", "Referenced lesson does not exist"

    effective_sync_id = sync_event_id or f"note_{uuid.uuid4().hex}"

    existing = conn.execute(
        "SELECT id, student_id, lesson_id, title, body, language, sync_event_id, created_at, updated_at "
        "FROM notes WHERE sync_event_id = ?;",
        (effective_sync_id,),
    ).fetchone()
    if existing is not None:
        if existing["student_id"] != student_id:
            return None, "conflict", "sync_event_id belongs to another student"
        return dict(existing), "duplicate", None

    cur = conn.execute(
        """
        INSERT INTO notes (student_id, lesson_id, title, body, language, sync_event_id)
        VALUES (?, ?, ?, ?, ?, ?);
        """,
        (student_id, lesson_id, title, body, language, effective_sync_id),
    )
    created = conn.execute(
        "SELECT id, student_id, lesson_id, title, body, language, sync_event_id, created_at, updated_at "
        "FROM notes WHERE id = ?;",
        (cur.lastrowid,),
    ).fetchone()
    return dict(created), "created", None


def update_student_note(conn, note_id, student_id, updates):
    """Update a note after verifying ownership."""
    existing = conn.execute(
        "SELECT id, student_id FROM notes WHERE id = ?;", (note_id,)
    ).fetchone()
    if existing is None:
        return None, "not_found", "Note not found"
    if existing["student_id"] != student_id:
        return None, "forbidden", "Cannot modify another student's note"

    if "lesson_id" in updates and updates["lesson_id"] is not None:
        lesson_exists = conn.execute(
            "SELECT 1 FROM lessons WHERE id = ?;", (updates["lesson_id"],)
        ).fetchone()
        if lesson_exists is None:
            return None, "not_found", "Referenced lesson does not exist"

    set_clauses = [f"{col} = ?" for col in updates.keys()]
    set_clauses.append("updated_at = CURRENT_TIMESTAMP")
    params = [*updates.values(), note_id]

    conn.execute(
        f"UPDATE notes SET {', '.join(set_clauses)} WHERE id = ?;",
        params,
    )
    updated = conn.execute(
        "SELECT id, student_id, lesson_id, title, body, language, sync_event_id, created_at, updated_at "
        "FROM notes WHERE id = ?;",
        (note_id,),
    ).fetchone()
    return dict(updated), "updated", None


def delete_student_note(conn, note_id, student_id):
    """Delete a note after verifying ownership."""
    existing = conn.execute(
        "SELECT id, student_id FROM notes WHERE id = ?;", (note_id,)
    ).fetchone()
    if existing is None:
        return "not_found", "Note not found"
    if existing["student_id"] != student_id:
        return "forbidden", "Cannot delete another student's note"

    conn.execute("DELETE FROM notes WHERE id = ?;", (note_id,))
    return "deleted", None
