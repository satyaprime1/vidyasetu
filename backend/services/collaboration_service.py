"""Collaborative Learning, Peer Teaching & Socratic Discussion Service (Round 11)."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any

from database import db_session, db_transaction

GROUP_STATUSES = frozenset({"active", "archived", "closed"})
GROUP_ROLES = frozenset({"owner", "facilitator", "member"})
PEER_TEACHING_STATUSES = frozenset({"scheduled", "active", "completed", "cancelled"})
DISCUSSION_STATUSES = frozenset({"open", "closed", "archived"})
PARTICIPANT_ROLES = frozenset({"participant", "facilitator", "ai_guide"})
SENDER_ROLES = frozenset({"student", "facilitator", "ai_guide", "system"})
MESSAGE_MODERATION_STATUSES = frozenset({"visible", "flagged", "hidden"})


class CollaborationError(Exception):
    def __init__(self, message: str, status_code: int = 400, error_code: str = "COLLABORATION_ERROR") -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _dump_json(value: Any, default: str = "{}") -> str:
    return json.dumps(value if value is not None else json.loads(default), ensure_ascii=False, sort_keys=True)


def _load_json(raw: str | None, fallback: Any) -> Any:
    if not raw:
        return fallback
    try:
        return json.loads(raw)
    except (TypeError, ValueError):
        return fallback


def _ensure_group_member(conn, group_id: int, actor_id: str, *, require_manager: bool = False) -> str:
    member = conn.execute(
        """
        SELECT role, status FROM learning_group_members
        WHERE group_id = ? AND student_id = ?
        """,
        (group_id, actor_id),
    ).fetchone()
    if member is None or member["status"] != "active":
        raise CollaborationError("Access denied: user is not an active member of this group.", 403, "FORBIDDEN")
    if require_manager and member["role"] not in {"owner", "facilitator"}:
        raise CollaborationError("Only group owners or facilitators can perform this action.", 403, "FORBIDDEN")
    return member["role"]


def _serialize_group(row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "group_code": row["group_code"],
        "name": row["name"],
        "description": row["description"],
        "subject": row["subject"],
        "lesson_id": row["lesson_id"],
        "owner_student_id": row["owner_student_id"],
        "status": row["status"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def create_learning_group(owner_student_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    name = payload.get("name")
    if not isinstance(name, str) or not name.strip():
        raise CollaborationError("Field 'name' must be a non-empty string.", 400)

    lesson_id = payload.get("lesson_id")
    now = _utc_now()
    group_code = payload.get("group_code") or f"grp-{uuid.uuid4().hex[:10]}"

    with db_transaction() as conn:
        if lesson_id is not None:
            if conn.execute("SELECT id FROM lessons WHERE id = ?", (lesson_id,)).fetchone() is None:
                raise CollaborationError(f"Lesson {lesson_id} not found.", 404)

        if conn.execute("SELECT id FROM learning_groups WHERE group_code = ?", (group_code,)).fetchone():
            raise CollaborationError(f"Group with group_code '{group_code}' already exists.", 409)

        cursor = conn.execute(
            """
            INSERT INTO learning_groups (
                group_code, name, description, subject, lesson_id, owner_student_id, status, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, 'active', ?, ?)
            """,
            (
                group_code,
                name.strip(),
                payload.get("description"),
                payload.get("subject"),
                lesson_id,
                owner_student_id,
                now,
                now,
            ),
        )
        group_id = int(cursor.lastrowid)
        conn.execute(
            """
            INSERT INTO learning_group_members (group_id, student_id, role, status, joined_at, updated_at)
            VALUES (?, ?, 'owner', 'active', ?, ?)
            """,
            (group_id, owner_student_id, now, now),
        )
        conn.execute(
            """
            INSERT INTO learning_group_history (
                group_id, student_id, actor_id, event_type, previous_role, new_role, details_json, created_at
            )
            VALUES (?, ?, ?, 'group_created', NULL, 'owner', '{}', ?)
            """,
            (group_id, owner_student_id, owner_student_id, now),
        )
        row = conn.execute("SELECT * FROM learning_groups WHERE id = ?", (group_id,)).fetchone()
        return _serialize_group(row)


def list_student_groups(student_id: str, *, is_admin_or_internal: bool = False) -> list[dict[str, Any]]:
    with db_session() as conn:
        if is_admin_or_internal and not student_id:
            rows = conn.execute("SELECT * FROM learning_groups ORDER BY updated_at DESC, id DESC").fetchall()
        else:
            rows = conn.execute(
                """
                SELECT g.*
                FROM learning_groups g
                JOIN learning_group_members m ON m.group_id = g.id
                WHERE m.student_id = ? AND m.status = 'active'
                ORDER BY g.updated_at DESC, g.id DESC
                """,
                (student_id,),
            ).fetchall()
        return [_serialize_group(r) for r in rows]


def get_group_detail(group_id: int, actor_id: str, *, is_admin_or_internal: bool = False) -> dict[str, Any]:
    with db_session() as conn:
        row = conn.execute("SELECT * FROM learning_groups WHERE id = ?", (group_id,)).fetchone()
        if row is None:
            raise CollaborationError(f"Learning group {group_id} not found.", 404)
        if not is_admin_or_internal:
            _ensure_group_member(conn, group_id, actor_id)
        members = conn.execute(
            """
            SELECT id, group_id, student_id, role, status, joined_at, updated_at
            FROM learning_group_members
            WHERE group_id = ? AND status = 'active'
            ORDER BY id ASC
            """,
            (group_id,),
        ).fetchall()
        result = _serialize_group(row)
        result["members"] = [dict(m) for m in members]
        return result


def add_group_member(
    group_id: int,
    actor_id: str,
    payload: dict[str, Any],
    *,
    is_admin_or_internal: bool = False,
) -> dict[str, Any]:
    target_student = payload.get("student_id")
    if not isinstance(target_student, str) or not target_student.strip():
        raise CollaborationError("Field 'student_id' must be a non-empty string.", 400)
    target_student = target_student.strip()

    role = payload.get("role", "member")
    if role not in {"facilitator", "member"}:
        raise CollaborationError("Role for added member must be 'facilitator' or 'member'.", 400)

    with db_transaction() as conn:
        grp = conn.execute("SELECT * FROM learning_groups WHERE id = ?", (group_id,)).fetchone()
        if grp is None:
            raise CollaborationError(f"Learning group {group_id} not found.", 404)
        if grp["status"] != "active":
            raise CollaborationError(f"Cannot add members to a {grp['status']} group.", 409)
        if not is_admin_or_internal:
            _ensure_group_member(conn, group_id, actor_id, require_manager=True)

        existing = conn.execute(
            "SELECT * FROM learning_group_members WHERE group_id = ? AND student_id = ?",
            (group_id, target_student),
        ).fetchone()
        now = _utc_now()
        if existing is not None:
            if existing["status"] == "active":
                raise CollaborationError("Student is already an active member of this group.", 409)
            conn.execute(
                "UPDATE learning_group_members SET role = ?, status = 'active', updated_at = ? WHERE id = ?",
                (role, now, existing["id"]),
            )
            event_type = "member_rejoined"
        else:
            conn.execute(
                """
                INSERT INTO learning_group_members (group_id, student_id, role, status, joined_at, updated_at)
                VALUES (?, ?, ?, 'active', ?, ?)
                """,
                (group_id, target_student, role, now, now),
            )
            event_type = "member_added"

        conn.execute(
            """
            INSERT INTO learning_group_history (
                group_id, student_id, actor_id, event_type, previous_role, new_role, details_json, created_at
            )
            VALUES (?, ?, ?, ?, NULL, ?, '{}', ?)
            """,
            (group_id, target_student, actor_id, event_type, role, now),
        )
        member = conn.execute(
            "SELECT * FROM learning_group_members WHERE group_id = ? AND student_id = ?",
            (group_id, target_student),
        ).fetchone()
        return dict(member)


def remove_group_member(
    group_id: int,
    target_student_id: str,
    actor_id: str,
    *,
    is_admin_or_internal: bool = False,
) -> dict[str, Any]:
    with db_transaction() as conn:
        grp = conn.execute("SELECT * FROM learning_groups WHERE id = ?", (group_id,)).fetchone()
        if grp is None:
            raise CollaborationError(f"Learning group {group_id} not found.", 404)
        if not is_admin_or_internal and actor_id != target_student_id:
            _ensure_group_member(conn, group_id, actor_id, require_manager=True)

        member = conn.execute(
            "SELECT * FROM learning_group_members WHERE group_id = ? AND student_id = ? AND status = 'active'",
            (group_id, target_student_id),
        ).fetchone()
        if member is None:
            raise CollaborationError("Active group member not found.", 404)
        if member["role"] == "owner":
            raise CollaborationError("Cannot remove the group owner.", 409)

        now = _utc_now()
        new_status = "left" if actor_id == target_student_id else "removed"
        conn.execute(
            "UPDATE learning_group_members SET status = ?, updated_at = ? WHERE id = ?",
            (new_status, now, member["id"]),
        )
        conn.execute(
            """
            INSERT INTO learning_group_history (
                group_id, student_id, actor_id, event_type, previous_role, new_role, details_json, created_at
            )
            VALUES (?, ?, ?, ?, ?, NULL, '{}', ?)
            """,
            (group_id, target_student_id, actor_id, f"member_{new_status}", member["role"], now),
        )
        return {"group_id": group_id, "student_id": target_student_id, "status": new_status}


def update_group_member_role(
    group_id: int,
    target_student_id: str,
    actor_id: str,
    new_role: str,
    *,
    is_admin_or_internal: bool = False,
) -> dict[str, Any]:
    if new_role not in {"facilitator", "member"}:
        raise CollaborationError("Field 'role' must be 'facilitator' or 'member'.", 400)

    with db_transaction() as conn:
        grp = conn.execute("SELECT * FROM learning_groups WHERE id = ?", (group_id,)).fetchone()
        if grp is None:
            raise CollaborationError(f"Learning group {group_id} not found.", 404)
        if not is_admin_or_internal:
            caller_role = _ensure_group_member(conn, group_id, actor_id, require_manager=True)
            if caller_role != "owner":
                raise CollaborationError("Only the group owner can change member roles.", 403, "FORBIDDEN")

        member = conn.execute(
            "SELECT * FROM learning_group_members WHERE group_id = ? AND student_id = ? AND status = 'active'",
            (group_id, target_student_id),
        ).fetchone()
        if member is None:
            raise CollaborationError("Active group member not found.", 404)
        if member["role"] == "owner":
            raise CollaborationError("Cannot change the owner's role.", 409)

        now = _utc_now()
        conn.execute(
            "UPDATE learning_group_members SET role = ?, updated_at = ? WHERE id = ?",
            (new_role, now, member["id"]),
        )
        conn.execute(
            """
            INSERT INTO learning_group_history (
                group_id, student_id, actor_id, event_type, previous_role, new_role, details_json, created_at
            )
            VALUES (?, ?, ?, 'role_updated', ?, ?, '{}', ?)
            """,
            (group_id, target_student_id, actor_id, member["role"], new_role, now),
        )
        updated = conn.execute("SELECT * FROM learning_group_members WHERE id = ?", (member["id"],)).fetchone()
        return dict(updated)


def get_group_history(group_id: int, actor_id: str, *, is_admin_or_internal: bool = False) -> list[dict[str, Any]]:
    with db_session() as conn:
        if conn.execute("SELECT id FROM learning_groups WHERE id = ?", (group_id,)).fetchone() is None:
            raise CollaborationError(f"Learning group {group_id} not found.", 404)
        if not is_admin_or_internal:
            _ensure_group_member(conn, group_id, actor_id)
        rows = conn.execute(
            "SELECT * FROM learning_group_history WHERE group_id = ? ORDER BY created_at DESC, id DESC",
            (group_id,),
        ).fetchall()
        return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Peer Teaching
# ---------------------------------------------------------------------------


def _serialize_peer_session(row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "session_code": row["session_code"],
        "group_id": row["group_id"],
        "teacher_student_id": row["teacher_student_id"],
        "learner_student_id": row["learner_student_id"],
        "lesson_id": row["lesson_id"],
        "topic": row["topic"],
        "description": row["description"],
        "status": row["status"],
        "scheduled_at": row["scheduled_at"],
        "completed_at": row["completed_at"],
        "evidence_refs": _load_json(row["evidence_refs_json"], []),
        "feedback": _load_json(row["feedback_json"], {}),
        "idempotency_key": row["idempotency_key"],
        "proves_mastery": False,
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def create_peer_teaching_session(actor_id: str, payload: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    teacher_id = payload.get("teacher_student_id")
    learner_id = payload.get("learner_student_id")
    if not isinstance(teacher_id, str) or not teacher_id.strip():
        raise CollaborationError("Field 'teacher_student_id' must be a non-empty string.", 400)
    if not isinstance(learner_id, str) or not learner_id.strip():
        raise CollaborationError("Field 'learner_student_id' must be a non-empty string.", 400)
    teacher_id = teacher_id.strip()
    learner_id = learner_id.strip()
    if teacher_id == learner_id:
        raise CollaborationError("Teacher and learner must be different students.", 400)

    idem = payload.get("idempotency_key")
    with db_transaction() as conn:
        if idem:
            existing = conn.execute(
                "SELECT * FROM peer_teaching_sessions WHERE idempotency_key = ?",
                (idem,),
            ).fetchone()
            if existing is not None:
                return _serialize_peer_session(existing), True

        group_id = payload.get("group_id")
        if group_id is not None:
            grp = conn.execute("SELECT id, status FROM learning_groups WHERE id = ?", (group_id,)).fetchone()
            if grp is None:
                raise CollaborationError(f"Learning group {group_id} not found.", 404)
            if grp["status"] != "active":
                raise CollaborationError(f"Cannot create peer teaching session in a {grp['status']} group.", 409)

        lesson_id = payload.get("lesson_id")
        if lesson_id is not None:
            if conn.execute("SELECT id FROM lessons WHERE id = ?", (lesson_id,)).fetchone() is None:
                raise CollaborationError(f"Lesson {lesson_id} not found.", 404)

        now = _utc_now()
        cursor = conn.execute(
            """
            INSERT INTO peer_teaching_sessions (
                session_code, group_id, teacher_student_id, learner_student_id,
                lesson_id, topic, description, status, scheduled_at,
                evidence_refs_json, feedback_json, idempotency_key, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, 'scheduled', ?, ?, ?, ?, ?, ?)
            """,
            (
                f"pt-{uuid.uuid4().hex[:10]}",
                group_id,
                teacher_id,
                learner_id,
                lesson_id,
                payload.get("topic"),
                payload.get("description"),
                payload.get("scheduled_at") or now,
                _dump_json(payload.get("evidence_refs", []), "[]"),
                _dump_json(payload.get("feedback", {}), "{}"),
                idem,
                now,
                now,
            ),
        )
        row = conn.execute("SELECT * FROM peer_teaching_sessions WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return _serialize_peer_session(row), False


def list_peer_teaching_sessions(student_id: str) -> list[dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT * FROM peer_teaching_sessions
            WHERE teacher_student_id = ? OR learner_student_id = ?
            ORDER BY created_at DESC, id DESC
            """,
            (student_id, student_id),
        ).fetchall()
        return [_serialize_peer_session(r) for r in rows]


def update_peer_teaching_session(
    session_id: int,
    actor_id: str,
    payload: dict[str, Any],
    *,
    is_admin_or_internal: bool = False,
) -> dict[str, Any]:
    with db_transaction() as conn:
        row = conn.execute("SELECT * FROM peer_teaching_sessions WHERE id = ?", (session_id,)).fetchone()
        if row is None:
            raise CollaborationError(f"Peer teaching session {session_id} not found.", 404)
        if not is_admin_or_internal and actor_id not in {row["teacher_student_id"], row["learner_student_id"]}:
            raise CollaborationError("Access denied to peer teaching session.", 403, "FORBIDDEN")

        status = payload.get("status", row["status"])
        if status not in PEER_TEACHING_STATUSES:
            raise CollaborationError(f"Invalid status '{status}'.", 400)

        feedback = payload["feedback"] if "feedback" in payload else _load_json(row["feedback_json"], {})
        evidence_refs = (
            payload["evidence_refs"] if "evidence_refs" in payload else _load_json(row["evidence_refs_json"], [])
        )
        now = _utc_now()
        completed_at = now if status == "completed" and row["completed_at"] is None else row["completed_at"]

        conn.execute(
            """
            UPDATE peer_teaching_sessions
            SET status = ?, feedback_json = ?, evidence_refs_json = ?, completed_at = ?, updated_at = ?
            WHERE id = ?
            """,
            (status, _dump_json(feedback), _dump_json(evidence_refs, "[]"), completed_at, now, session_id),
        )
        updated = conn.execute("SELECT * FROM peer_teaching_sessions WHERE id = ?", (session_id,)).fetchone()
        return _serialize_peer_session(updated)


# ---------------------------------------------------------------------------
# Socratic Discussions
# ---------------------------------------------------------------------------


def _serialize_discussion(row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "discussion_code": row["discussion_code"],
        "group_id": row["group_id"],
        "created_by": row["created_by"],
        "lesson_id": row["lesson_id"],
        "topic": row["topic"],
        "question_ref": row["question_ref"],
        "title": row["title"],
        "status": row["status"],
        "moderation_status": row["moderation_status"],
        "evidence_refs": _load_json(row["evidence_refs_json"], []),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "closed_at": row["closed_at"],
    }


def _ensure_discussion_participant(conn, discussion_id: int, actor_id: str) -> None:
    part = conn.execute(
        "SELECT id FROM socratic_discussion_participants WHERE discussion_id = ? AND student_id = ?",
        (discussion_id, actor_id),
    ).fetchone()
    if part is None:
        raise CollaborationError("Access denied: user is not a participant of this discussion.", 403, "FORBIDDEN")


def create_socratic_discussion(creator_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    title = payload.get("title")
    if not isinstance(title, str) or not title.strip():
        raise CollaborationError("Field 'title' must be a non-empty string.", 400)

    participants = payload.get("participants", [])
    if not isinstance(participants, list):
        raise CollaborationError("Field 'participants' must be a list.", 400)

    now = _utc_now()
    with db_transaction() as conn:
        group_id = payload.get("group_id")
        if group_id is not None:
            grp = conn.execute("SELECT id, status FROM learning_groups WHERE id = ?", (group_id,)).fetchone()
            if grp is None:
                raise CollaborationError(f"Learning group {group_id} not found.", 404)
            if grp["status"] != "active":
                raise CollaborationError(f"Cannot create discussion in a {grp['status']} group.", 409)

        lesson_id = payload.get("lesson_id")
        if lesson_id is not None:
            if conn.execute("SELECT id FROM lessons WHERE id = ?", (lesson_id,)).fetchone() is None:
                raise CollaborationError(f"Lesson {lesson_id} not found.", 404)

        cursor = conn.execute(
            """
            INSERT INTO socratic_discussions (
                discussion_code, group_id, created_by, lesson_id, topic,
                question_ref, title, status, moderation_status, evidence_refs_json,
                created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, 'open', 'clean', ?, ?, ?)
            """,
            (
                f"disc-{uuid.uuid4().hex[:10]}",
                group_id,
                creator_id,
                lesson_id,
                payload.get("topic"),
                payload.get("question_ref"),
                title.strip(),
                _dump_json(payload.get("evidence_refs", []), "[]"),
                now,
                now,
            ),
        )
        discussion_id = int(cursor.lastrowid)
        all_participants = {creator_id} | {str(p).strip() for p in participants if isinstance(p, str) and p.strip()}
        for pid in sorted(all_participants):
            role = "facilitator" if pid == creator_id else "participant"
            conn.execute(
                """
                INSERT INTO socratic_discussion_participants (discussion_id, student_id, role, joined_at)
                VALUES (?, ?, ?, ?)
                """,
                (discussion_id, pid, role, now),
            )
        row = conn.execute("SELECT * FROM socratic_discussions WHERE id = ?", (discussion_id,)).fetchone()
        return _serialize_discussion(row)


def post_discussion_message(
    discussion_id: int,
    sender_id: str,
    payload: dict[str, Any],
    *,
    is_admin_or_internal: bool = False,
) -> tuple[dict[str, Any], bool]:
    content = payload.get("content")
    if not isinstance(content, str) or not content.strip():
        raise CollaborationError("Field 'content' must be a non-empty string.", 400)
    if len(content.strip()) > 4000:
        raise CollaborationError("Message content exceeds maximum length of 4000 characters.", 400)

    sender_role = payload.get("sender_role", "student")
    if sender_role not in SENDER_ROLES:
        raise CollaborationError(f"Invalid sender_role '{sender_role}'.", 400)

    idem = payload.get("idempotency_key")
    with db_transaction() as conn:
        disc = conn.execute("SELECT * FROM socratic_discussions WHERE id = ?", (discussion_id,)).fetchone()
        if disc is None:
            raise CollaborationError(f"Discussion {discussion_id} not found.", 404)
        if disc["status"] != "open":
            raise CollaborationError(f"Cannot post to a {disc['status']} discussion.", 409)
        if not is_admin_or_internal:
            _ensure_discussion_participant(conn, discussion_id, sender_id)

        if idem:
            existing = conn.execute(
                "SELECT * FROM socratic_discussion_messages WHERE idempotency_key = ?",
                (idem,),
            ).fetchone()
            if existing is not None:
                return dict(existing), True

        now = _utc_now()
        cursor = conn.execute(
            """
            INSERT INTO socratic_discussion_messages (
                discussion_id, sender_id, sender_role, content,
                moderation_status, evidence_refs_json, idempotency_key, created_at
            )
            VALUES (?, ?, ?, ?, 'visible', ?, ?, ?)
            """,
            (
                discussion_id,
                sender_id,
                sender_role,
                content.strip(),
                _dump_json(payload.get("evidence_refs", []), "[]"),
                idem,
                now,
            ),
        )
        conn.execute("UPDATE socratic_discussions SET updated_at = ? WHERE id = ?", (now, discussion_id))
        row = conn.execute("SELECT * FROM socratic_discussion_messages WHERE id = ?", (cursor.lastrowid,)).fetchone()
        res = dict(row)
        res["evidence_refs"] = _load_json(res.pop("evidence_refs_json", "[]"), [])
        return res, False


def list_discussion_messages(
    discussion_id: int,
    actor_id: str,
    *,
    is_admin_or_internal: bool = False,
) -> dict[str, Any]:
    with db_session() as conn:
        disc = conn.execute("SELECT * FROM socratic_discussions WHERE id = ?", (discussion_id,)).fetchone()
        if disc is None:
            raise CollaborationError(f"Discussion {discussion_id} not found.", 404)
        if not is_admin_or_internal:
            _ensure_discussion_participant(conn, discussion_id, actor_id)

        rows = conn.execute(
            """
            SELECT * FROM socratic_discussion_messages
            WHERE discussion_id = ? AND moderation_status != 'hidden'
            ORDER BY created_at ASC, id ASC
            """,
            (discussion_id,),
        ).fetchall()
        messages = []
        for r in rows:
            d = dict(r)
            d["evidence_refs"] = _load_json(d.pop("evidence_refs_json", "[]"), [])
            messages.append(d)
        return {"discussion": _serialize_discussion(disc), "messages": messages}


def moderate_discussion_message(
    message_id: int,
    moderation_status: str,
    reason: str | None = None,
) -> dict[str, Any]:
    if moderation_status not in MESSAGE_MODERATION_STATUSES:
        raise CollaborationError(
            f"Field 'moderation_status' must be one of {sorted(MESSAGE_MODERATION_STATUSES)}.",
            400,
        )
    with db_transaction() as conn:
        msg = conn.execute("SELECT * FROM socratic_discussion_messages WHERE id = ?", (message_id,)).fetchone()
        if msg is None:
            raise CollaborationError(f"Discussion message {message_id} not found.", 404)
        conn.execute(
            "UPDATE socratic_discussion_messages SET moderation_status = ?, moderation_reason = ? WHERE id = ?",
            (moderation_status, reason, message_id),
        )
        updated = conn.execute("SELECT * FROM socratic_discussion_messages WHERE id = ?", (message_id,)).fetchone()
        res = dict(updated)
        res["evidence_refs"] = _load_json(res.pop("evidence_refs_json", "[]"), [])
        return res


def close_socratic_discussion(
    discussion_id: int,
    actor_id: str,
    *,
    is_admin_or_internal: bool = False,
) -> dict[str, Any]:
    with db_transaction() as conn:
        disc = conn.execute("SELECT * FROM socratic_discussions WHERE id = ?", (discussion_id,)).fetchone()
        if disc is None:
            raise CollaborationError(f"Discussion {discussion_id} not found.", 404)
        if not is_admin_or_internal and disc["created_by"] != actor_id:
            raise CollaborationError("Only the discussion creator or an admin can close this discussion.", 403, "FORBIDDEN")
        if disc["status"] == "closed":
            return _serialize_discussion(disc)
        now = _utc_now()
        conn.execute(
            "UPDATE socratic_discussions SET status = 'closed', closed_at = ?, updated_at = ? WHERE id = ?",
            (now, now, discussion_id),
        )
        updated = conn.execute("SELECT * FROM socratic_discussions WHERE id = ?", (discussion_id,)).fetchone()
        return _serialize_discussion(updated)


def update_group_status(
    group_id: int,
    actor_id: str,
    new_status: str,
    *,
    is_admin_or_internal: bool = False,
) -> dict[str, Any]:
    """Transition a learning group's lifecycle status ('active', 'archived', 'closed')."""
    if new_status not in GROUP_STATUSES:
        raise CollaborationError(f"Field 'status' must be one of {sorted(GROUP_STATUSES)}.", 400)

    with db_transaction() as conn:
        grp = conn.execute("SELECT * FROM learning_groups WHERE id = ?", (group_id,)).fetchone()
        if grp is None:
            raise CollaborationError(f"Learning group {group_id} not found.", 404)
        if not is_admin_or_internal:
            caller_role = _ensure_group_member(conn, group_id, actor_id, require_manager=True)
            if caller_role != "owner":
                raise CollaborationError("Only the group owner or an admin can change group status.", 403, "FORBIDDEN")

        now = _utc_now()
        conn.execute(
            "UPDATE learning_groups SET status = ?, updated_at = ? WHERE id = ?",
            (new_status, now, group_id),
        )
        conn.execute(
            """
            INSERT INTO learning_group_history (
                group_id, student_id, actor_id, event_type, previous_role, new_role, details_json, created_at
            )
            VALUES (?, ?, ?, 'status_updated', NULL, NULL, ?, ?)
            """,
            (
                group_id,
                grp["owner_student_id"],
                actor_id,
                _dump_json({"previous_status": grp["status"], "new_status": new_status}),
                now,
            ),
        )
        updated = conn.execute("SELECT * FROM learning_groups WHERE id = ?", (group_id,)).fetchone()
        return _serialize_group(updated)


def get_group_activity_summary(
    group_id: int,
    actor_id: str,
    *,
    is_admin_or_internal: bool = False,
) -> dict[str, Any]:
    """Aggregate active members, peer teaching sessions, and discussions for a group."""
    with db_session() as conn:
        grp = conn.execute("SELECT * FROM learning_groups WHERE id = ?", (group_id,)).fetchone()
        if grp is None:
            raise CollaborationError(f"Learning group {group_id} not found.", 404)
        if not is_admin_or_internal:
            _ensure_group_member(conn, group_id, actor_id)

        member_count = conn.execute(
            "SELECT COUNT(*) AS cnt FROM learning_group_members WHERE group_id = ? AND status = 'active'",
            (group_id,),
        ).fetchone()["cnt"]
        pt_row = conn.execute(
            """
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) AS completed
            FROM peer_teaching_sessions
            WHERE group_id = ?
            """,
            (group_id,),
        ).fetchone()
        disc_row = conn.execute(
            """
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN status = 'open' THEN 1 ELSE 0 END) AS open_count
            FROM socratic_discussions
            WHERE group_id = ?
            """,
            (group_id,),
        ).fetchone()
        msg_count = conn.execute(
            """
            SELECT COUNT(*) AS cnt
            FROM socratic_discussion_messages m
            JOIN socratic_discussions d ON d.id = m.discussion_id
            WHERE d.group_id = ? AND m.moderation_status != 'hidden'
            """,
            (group_id,),
        ).fetchone()["cnt"]

        return {
            "group_id": group_id,
            "group_code": grp["group_code"],
            "status": grp["status"],
            "active_members": int(member_count or 0),
            "peer_teaching_sessions": {
                "total": int(pt_row["total"] or 0),
                "completed": int(pt_row["completed"] or 0),
            },
            "socratic_discussions": {
                "total": int(disc_row["total"] or 0),
                "open": int(disc_row["open_count"] or 0),
                "visible_messages": int(msg_count or 0),
            },
        }


def add_discussion_participant(
    discussion_id: int,
    actor_id: str,
    target_student_id: str,
    *,
    role: str = "participant",
    is_admin_or_internal: bool = False,
) -> dict[str, Any]:
    """Add a participant to an open Socratic discussion."""
    if not isinstance(target_student_id, str) or not target_student_id.strip():
        raise CollaborationError("Field 'student_id' must be a non-empty string.", 400)
    if role not in PARTICIPANT_ROLES:
        raise CollaborationError(f"Field 'role' must be one of {sorted(PARTICIPANT_ROLES)}.", 400)

    target_id = target_student_id.strip()
    with db_transaction() as conn:
        disc = conn.execute("SELECT * FROM socratic_discussions WHERE id = ?", (discussion_id,)).fetchone()
        if disc is None:
            raise CollaborationError(f"Discussion {discussion_id} not found.", 404)
        if disc["status"] != "open":
            raise CollaborationError(f"Cannot add participants to a {disc['status']} discussion.", 409)
        if not is_admin_or_internal:
            caller = conn.execute(
                "SELECT role FROM socratic_discussion_participants WHERE discussion_id = ? AND student_id = ?",
                (discussion_id, actor_id),
            ).fetchone()
            if caller is None or (disc["created_by"] != actor_id and caller["role"] != "facilitator"):
                raise CollaborationError(
                    "Only the discussion creator or facilitator can add participants.",
                    403,
                    "FORBIDDEN",
                )

        existing = conn.execute(
            "SELECT id FROM socratic_discussion_participants WHERE discussion_id = ? AND student_id = ?",
            (discussion_id, target_id),
        ).fetchone()
        if existing is not None:
            raise CollaborationError("Student is already a participant in this discussion.", 409)

        now = _utc_now()
        cursor = conn.execute(
            """
            INSERT INTO socratic_discussion_participants (discussion_id, student_id, role, joined_at)
            VALUES (?, ?, ?, ?)
            """,
            (discussion_id, target_id, role, now),
        )
        row = conn.execute(
            "SELECT * FROM socratic_discussion_participants WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()
        return dict(row)
