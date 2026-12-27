"""Learning goals, milestone tracking, and goal progress history service."""

from datetime import date, datetime, timezone
import re
from database import db_session, db_transaction
from services.learning_insights_service import invalidate_insights_cache

VALID_GOAL_STATUSES = frozenset({"active", "completed", "paused", "overdue"})
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class LearningGoalError(Exception):
    """Domain validation, ownership, or state error for learning goals."""

    def __init__(self, message, status_code=400, code="goal_error"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


def _parse_deadline(value, reference_date=None):
    if value is None:
        return None
    if not isinstance(value, str) or not DATE_RE.match(value.strip()):
        raise LearningGoalError("'deadline' must be a valid YYYY-MM-DD date", 400, "invalid_date")
    try:
        dl = date.fromisoformat(value.strip())
    except ValueError as exc:
        raise LearningGoalError("'deadline' is not a valid calendar date", 400, "invalid_date") from exc
    ref = date.fromisoformat(reference_date) if reference_date else datetime.now(timezone.utc).date()
    if dl < ref:
        raise LearningGoalError("'deadline' cannot be in the past", 400, "unrealistic_deadline")
    return dl.isoformat()


def _parse_int(value, field_name, min_v, max_v):
    if isinstance(value, bool) or not isinstance(value, int) or value < min_v or value > max_v:
        raise LearningGoalError(
            f"'{field_name}' must be an integer between {min_v} and {max_v}",
            400,
            "invalid_target",
        )
    return value


def _get_owned_goal(conn, goal_id, student_id, is_admin=False):
    row = conn.execute("SELECT * FROM study_goals WHERE id = ?;", (goal_id,)).fetchone()
    if not row:
        raise LearningGoalError("Learning goal not found", 404, "goal_not_found")
    if not is_admin and row["student_id"] != student_id:
        raise LearningGoalError(
            "Forbidden: cannot access another student's learning goal",
            403,
            "forbidden",
        )
    return row


def _effective_status(goal_row, ref_iso):
    status = goal_row["status"] or "active"
    deadline = goal_row["deadline"]
    if status == "active" and deadline and deadline < ref_iso:
        return "overdue"
    return status


def create_learning_goal(db_path, student_id, data, reference_date=None):
    """Create a measurable learning goal with optional deadline and milestones."""
    title = data.get("title")
    if not isinstance(title, str) or not title.strip():
        raise LearningGoalError("'title' must be a non-empty string", 400, "invalid_title")
    title = title.strip()

    daily_lessons = _parse_int(data.get("daily_lesson_target", 1), "daily_lesson_target", 1, 50)
    weekly_lessons = _parse_int(
        data.get("weekly_lesson_target", max(5, daily_lessons)),
        "weekly_lesson_target",
        1,
        200,
    )
    if weekly_lessons < daily_lessons:
        raise LearningGoalError(
            "'weekly_lesson_target' cannot be smaller than 'daily_lesson_target'",
            400,
            "unrealistic_goal",
        )
    daily_minutes = _parse_int(data.get("daily_study_minutes", 30), "daily_study_minutes", 5, 600)
    weekly_minutes = _parse_int(
        data.get("weekly_study_minutes", max(150, daily_minutes)),
        "weekly_study_minutes",
        5,
        4200,
    )
    target_quiz_score = data.get("target_quiz_score")
    if target_quiz_score is not None:
        target_quiz_score = _parse_int(target_quiz_score, "target_quiz_score", 0, 100)

    deadline = _parse_deadline(data.get("deadline"), reference_date=reference_date)
    plan_id = data.get("plan_id")
    if plan_id is not None:
        plan_id = _parse_int(plan_id, "plan_id", 1, 10**9)

    milestones = data.get("milestones") or []
    if not isinstance(milestones, list):
        raise LearningGoalError("'milestones' must be an array", 400, "invalid_milestones")
    parsed_milestones = []
    for item in milestones:
        if not isinstance(item, dict) or not isinstance(item.get("title"), str) or not item["title"].strip():
            raise LearningGoalError("Each milestone must include a non-empty 'title'", 400, "invalid_milestones")
        tv = _parse_int(item.get("target_value", 1), "milestone.target_value", 1, 1000)
        parsed_milestones.append((item["title"].strip(), tv))

    now_iso = datetime.now(timezone.utc).isoformat()
    with db_transaction(db_path, immediate=True) as conn:
        if plan_id is not None:
            p = conn.execute("SELECT student_id FROM study_plans WHERE id = ?;", (plan_id,)).fetchone()
            if not p:
                raise LearningGoalError("Referenced study plan not found", 404, "plan_not_found")
            if p["student_id"] != student_id:
                raise LearningGoalError("Forbidden: plan belongs to another student", 403, "forbidden")

        cur = conn.execute(
            """
            INSERT INTO study_goals (
                student_id, plan_id, title, daily_lesson_target, weekly_lesson_target,
                daily_study_minutes, weekly_study_minutes, target_quiz_score,
                deadline, status, is_active, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', 1, ?, ?);
            """,
            (
                student_id,
                plan_id,
                title,
                daily_lessons,
                weekly_lessons,
                daily_minutes,
                weekly_minutes,
                target_quiz_score,
                deadline,
                now_iso,
                now_iso,
            ),
        )
        goal_id = cur.lastrowid

        for m_title, m_target in parsed_milestones:
            conn.execute(
                """
                INSERT INTO learning_goal_milestones (
                    goal_id, student_id, title, target_value, current_value,
                    is_completed, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, 0, 0, ?, ?);
                """,
                (goal_id, student_id, m_title, m_target, now_iso, now_iso),
            )

        conn.execute(
            """
            INSERT INTO learning_goal_history (
                goal_id, student_id, event_type, previous_status, new_status,
                progress_percent, details, recorded_at
            )
            VALUES (?, ?, 'goal_created', NULL, 'active', 0.0, ?, ?);
            """,
            (goal_id, student_id, f"Created goal '{title}'", now_iso),
        )

        row = conn.execute("SELECT * FROM study_goals WHERE id = ?;", (goal_id,)).fetchone()
        ms_rows = conn.execute(
            "SELECT * FROM learning_goal_milestones WHERE goal_id = ? ORDER BY id ASC;",
            (goal_id,),
        ).fetchall()

    invalidate_insights_cache(student_id)
    out = dict(row)
    out["milestones"] = [dict(m) for m in ms_rows]
    return out


def list_student_learning_goals(db_path, student_id, status=None, reference_date=None):
    """List a student's learning goals with optional status filtering (including overdue)."""
    if status is not None and status not in VALID_GOAL_STATUSES:
        raise LearningGoalError("Invalid goal status filter", 400, "invalid_status")
    ref_iso = (
        date.fromisoformat(reference_date).isoformat()
        if reference_date
        else datetime.now(timezone.utc).date().isoformat()
    )

    with db_session(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM study_goals WHERE student_id = ? ORDER BY id DESC;",
            (student_id,),
        ).fetchall()

    goals = []
    for r in rows:
        item = dict(r)
        eff = _effective_status(item, ref_iso)
        item["effective_status"] = eff
        if status is not None and eff != status:
            continue
        goals.append(item)
    return goals


def update_learning_goal(db_path, goal_id, student_id, data, is_admin=False):
    """Update a learning goal's targets, status, or milestone progress with history."""
    now_iso = datetime.now(timezone.utc).isoformat()
    with db_transaction(db_path, immediate=True) as conn:
        existing = _get_owned_goal(conn, goal_id, student_id, is_admin=is_admin)
        prev_status = existing["status"] or "active"

        new_title = existing["title"]
        if "title" in data:
            if not isinstance(data["title"], str) or not data["title"].strip():
                raise LearningGoalError("'title' must be a non-empty string", 400)
            new_title = data["title"].strip()

        new_status = prev_status
        if "status" in data:
            if data["status"] not in VALID_GOAL_STATUSES:
                raise LearningGoalError("Invalid goal status", 400)
            new_status = data["status"]

        new_deadline = existing["deadline"]
        if "deadline" in data:
            new_deadline = _parse_deadline(data["deadline"])

        daily_l = (
            _parse_int(data["daily_lesson_target"], "daily_lesson_target", 1, 50)
            if "daily_lesson_target" in data
            else int(existing["daily_lesson_target"])
        )
        weekly_l = (
            _parse_int(data["weekly_lesson_target"], "weekly_lesson_target", 1, 200)
            if "weekly_lesson_target" in data
            else int(existing["weekly_lesson_target"])
        )
        if weekly_l < daily_l:
            raise LearningGoalError("'weekly_lesson_target' cannot be less than 'daily_lesson_target'", 400)

        completed_at = existing["completed_at"]
        if new_status == "completed" and not completed_at:
            completed_at = now_iso

        is_active = 1 if new_status == "active" else 0
        conn.execute(
            """
            UPDATE study_goals
            SET title = ?, deadline = ?, status = ?, is_active = ?,
                daily_lesson_target = ?, weekly_lesson_target = ?,
                completed_at = ?, updated_at = ?
            WHERE id = ?;
            """,
            (new_title, new_deadline, new_status, is_active, daily_l, weekly_l, completed_at, now_iso, goal_id),
        )

        for upd in data.get("milestone_updates") or []:
            if not isinstance(upd, dict) or "milestone_id" not in upd:
                raise LearningGoalError("Each milestone update requires 'milestone_id'", 400)
            mid = _parse_int(upd["milestone_id"], "milestone_id", 1, 10**9)
            m_row = conn.execute(
                "SELECT * FROM learning_goal_milestones WHERE id = ? AND goal_id = ?;",
                (mid, goal_id),
            ).fetchone()
            if not m_row:
                raise LearningGoalError(f"Milestone {mid} not found on goal {goal_id}", 404)
            cur_val = (
                _parse_int(upd["current_value"], "current_value", 0, 10000)
                if "current_value" in upd
                else int(m_row["current_value"])
            )
            is_comp = 1 if (upd.get("is_completed") or cur_val >= int(m_row["target_value"])) else 0
            m_comp_at = now_iso if is_comp and not m_row["completed_at"] else m_row["completed_at"]
            conn.execute(
                """
                UPDATE learning_goal_milestones
                SET current_value = ?, is_completed = ?, completed_at = ?, updated_at = ?
                WHERE id = ?;
                """,
                (cur_val, is_comp, m_comp_at, now_iso, mid),
            )

        conn.execute(
            """
            INSERT INTO learning_goal_history (
                goal_id, student_id, event_type, previous_status, new_status,
                details, recorded_at
            )
            VALUES (?, ?, 'goal_updated', ?, ?, ?, ?);
            """,
            (goal_id, existing["student_id"], prev_status, new_status, "Goal updated", now_iso),
        )

        updated = conn.execute("SELECT * FROM study_goals WHERE id = ?;", (goal_id,)).fetchone()
        ms_rows = conn.execute(
            "SELECT * FROM learning_goal_milestones WHERE goal_id = ? ORDER BY id ASC;",
            (goal_id,),
        ).fetchall()

    invalidate_insights_cache(existing["student_id"])
    res = dict(updated)
    res["milestones"] = [dict(m) for m in ms_rows]
    return res


def get_learning_goal_progress(db_path, goal_id, student_id, is_admin=False, reference_date=None):
    """Return goal progress summary derived from verified activity, milestones, and history."""
    ref_iso = (
        date.fromisoformat(reference_date).isoformat()
        if reference_date
        else datetime.now(timezone.utc).date().isoformat()
    )
    with db_session(db_path) as conn:
        goal_row = _get_owned_goal(conn, goal_id, student_id, is_admin=is_admin)
        target_sid = goal_row["student_id"]
        milestones = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM learning_goal_milestones WHERE goal_id = ? ORDER BY id ASC;",
                (goal_id,),
            ).fetchall()
        ]
        history = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM learning_goal_history WHERE goal_id = ? ORDER BY id DESC LIMIT 20;",
                (goal_id,),
            ).fetchall()
        ]
        completed_lessons = conn.execute(
            "SELECT COUNT(*) FROM learning_progress WHERE student_id = ? AND status = 'completed';",
            (target_sid,),
        ).fetchone()[0]

    eff_status = _effective_status(goal_row, ref_iso)
    if milestones:
        done_ms = sum(1 for m in milestones if int(m["is_completed"]) == 1)
        progress_pct = round((done_ms / len(milestones)) * 100.0, 2)
    else:
        target = max(1, int(goal_row["weekly_lesson_target"]))
        progress_pct = round(min(100.0, (completed_lessons / target) * 100.0), 2)

    return {
        "goal": dict(goal_row),
        "effective_status": eff_status,
        "progress_percent": progress_pct,
        "verified_completed_lessons": int(completed_lessons),
        "milestones": milestones,
        "history": history,
    }
