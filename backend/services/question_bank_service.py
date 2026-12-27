"""Reusable Question Bank management service with versioning and answer-key protection."""

from datetime import datetime, timezone
import json
from database import db_session, db_transaction

VALID_QUESTION_TYPES = frozenset({"mcq", "multiple_choice", "true_false", "short_answer", "descriptive"})
OBJECTIVE_QUESTION_TYPES = frozenset({"mcq", "multiple_choice", "true_false"})
VALID_DIFFICULTIES = frozenset({"easy", "medium", "hard"})


class AssessmentDomainError(Exception):
    """Domain validation, ownership, state-transition, or conflict error."""

    def __init__(self, message, status_code=400, code="assessment_error"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


def utc_now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def serialize_question(row, include_answer_key=False):
    """Serialize a question_bank row, stripping answer keys unless explicitly authorized."""
    options = json.loads(row["options_json"]) if row["options_json"] else None
    item = {
        "id": row["id"],
        "subject": row["subject"],
        "topic": row["topic"],
        "question_type": row["question_type"],
        "difficulty": row["difficulty"],
        "question_text": row["question_text"],
        "options": options,
        "marks": row["marks"],
        "version": row["version"],
        "is_active": bool(row["is_active"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }
    if include_answer_key:
        item["correct_answer"] = row["correct_answer"]
        item["explanation"] = row["explanation"]
    return item


def _validate_question_payload(data, partial=False):
    cleaned = {}
    if not partial or "subject" in data:
        val = data.get("subject")
        if not isinstance(val, str) or not val.strip():
            raise AssessmentDomainError("'subject' must be a non-empty string", 400, "invalid_subject")
        cleaned["subject"] = val.strip()

    if not partial or "topic" in data:
        val = data.get("topic")
        if not isinstance(val, str) or not val.strip():
            raise AssessmentDomainError("'topic' must be a non-empty string", 400, "invalid_topic")
        cleaned["topic"] = val.strip()

    if not partial or "question_text" in data:
        val = data.get("question_text")
        if not isinstance(val, str) or not val.strip():
            raise AssessmentDomainError("'question_text' must be a non-empty string", 400, "invalid_question_text")
        cleaned["question_text"] = val.strip()

    if not partial or "question_type" in data:
        val = data.get("question_type", "mcq")
        if not isinstance(val, str) or val.strip().lower() not in VALID_QUESTION_TYPES:
            raise AssessmentDomainError(
                f"'question_type' must be one of: {', '.join(sorted(VALID_QUESTION_TYPES))}",
                400,
                "invalid_question_type",
            )
        cleaned["question_type"] = val.strip().lower()

    if not partial or "difficulty" in data:
        val = data.get("difficulty", "medium")
        if not isinstance(val, str) or val.strip().lower() not in VALID_DIFFICULTIES:
            raise AssessmentDomainError(
                f"'difficulty' must be one of: {', '.join(sorted(VALID_DIFFICULTIES))}",
                400,
                "invalid_difficulty",
            )
        cleaned["difficulty"] = val.strip().lower()

    if not partial or "marks" in data:
        marks = data.get("marks", 1)
        if isinstance(marks, bool) or not isinstance(marks, int) or marks < 1 or marks > 100:
            raise AssessmentDomainError("'marks' must be an integer between 1 and 100", 400, "invalid_marks")
        cleaned["marks"] = marks

    if "options" in data:
        opts = data.get("options")
        if opts is not None:
            if not isinstance(opts, list) or len(opts) < 2 or not all(isinstance(o, str) and o.strip() for o in opts):
                raise AssessmentDomainError("'options' must be a list of at least 2 non-empty strings", 400, "invalid_options")
            cleaned["options"] = [o.strip() for o in opts]
        else:
            cleaned["options"] = None

    if "correct_answer" in data:
        ans = data.get("correct_answer")
        if ans is not None and (not isinstance(ans, str) or not ans.strip()):
            raise AssessmentDomainError("'correct_answer' must be a non-empty string", 400, "invalid_correct_answer")
        cleaned["correct_answer"] = ans.strip() if isinstance(ans, str) else None

    if "explanation" in data:
        exp = data.get("explanation")
        cleaned["explanation"] = exp.strip() if isinstance(exp, str) and exp.strip() else None

    if "is_active" in data:
        if not isinstance(data.get("is_active"), bool):
            raise AssessmentDomainError("'is_active' must be a boolean", 400, "invalid_is_active")
        cleaned["is_active"] = 1 if data["is_active"] else 0

    if not partial:
        q_type = cleaned["question_type"]
        if q_type in OBJECTIVE_QUESTION_TYPES:
            opts = cleaned.get("options")
            ans = cleaned.get("correct_answer")
            if q_type == "true_false" and opts is None:
                opts = ["True", "False"]
                cleaned["options"] = opts
            if not opts:
                raise AssessmentDomainError(f"'options' is required for '{q_type}' questions", 400, "missing_options")
            if not ans or ans not in opts:
                raise AssessmentDomainError(
                    "'correct_answer' must match one of the provided 'options'",
                    400,
                    "invalid_correct_answer",
                )
    return cleaned


def create_question(db_path, data, created_by=None):
    """Create a new versioned question in the question bank."""
    cleaned = _validate_question_payload(data, partial=False)
    now_iso = utc_now_iso()
    options_json = json.dumps(cleaned.get("options")) if cleaned.get("options") is not None else None
    with db_transaction(db_path, immediate=True) as conn:
        cur = conn.execute(
            """
            INSERT INTO question_bank (
                subject, topic, question_type, difficulty, question_text,
                options_json, correct_answer, marks, explanation,
                version, is_active, created_by, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 1, ?, ?, ?);
            """,
            (
                cleaned["subject"],
                cleaned["topic"],
                cleaned["question_type"],
                cleaned["difficulty"],
                cleaned["question_text"],
                options_json,
                cleaned.get("correct_answer"),
                cleaned["marks"],
                cleaned.get("explanation"),
                created_by,
                now_iso,
                now_iso,
            ),
        )
        row = conn.execute("SELECT * FROM question_bank WHERE id = ?;", (cur.lastrowid,)).fetchone()
        return serialize_question(row, include_answer_key=True)


def list_questions(
    db_path,
    *,
    subject=None,
    topic=None,
    difficulty=None,
    question_type=None,
    active_only=True,
    page=1,
    limit=20,
    include_answer_key=False,
):
    """Search, filter, and paginate questions from the question bank."""
    clauses = []
    params = []
    if active_only:
        clauses.append("is_active = 1")
    if subject:
        clauses.append("LOWER(subject) = LOWER(?)")
        params.append(subject.strip())
    if topic:
        clauses.append("LOWER(topic) = LOWER(?)")
        params.append(topic.strip())
    if difficulty:
        d = difficulty.strip().lower()
        if d not in VALID_DIFFICULTIES:
            raise AssessmentDomainError("'difficulty' must be easy, medium, or hard", 400, "invalid_difficulty")
        clauses.append("difficulty = ?")
        params.append(d)
    if question_type:
        qt = question_type.strip().lower()
        if qt not in VALID_QUESTION_TYPES:
            raise AssessmentDomainError("Invalid 'question_type'", 400, "invalid_question_type")
        clauses.append("question_type = ?")
        params.append(qt)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    offset = (page - 1) * limit
    with db_session(db_path) as conn:
        total = conn.execute(f"SELECT COUNT(*) AS cnt FROM question_bank {where_sql};", params).fetchone()["cnt"]
        rows = conn.execute(
            f"SELECT * FROM question_bank {where_sql} ORDER BY id DESC LIMIT ? OFFSET ?;",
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
        "questions": [serialize_question(r, include_answer_key=include_answer_key) for r in rows],
    }


def update_question(db_path, question_id, data):
    """Update question metadata/content and bump version on content changes."""
    cleaned = _validate_question_payload(data, partial=True)
    if not cleaned:
        raise AssessmentDomainError("No valid fields provided for update", 400, "empty_update")
    now_iso = utc_now_iso()
    with db_transaction(db_path, immediate=True) as conn:
        existing = conn.execute("SELECT * FROM question_bank WHERE id = ?;", (question_id,)).fetchone()
        if not existing:
            raise AssessmentDomainError("Question not found", 404, "question_not_found")

        content_changed = any(
            k in cleaned for k in ("question_text", "options", "correct_answer", "marks", "question_type")
        )
        new_version = existing["version"] + (1 if content_changed else 0)
        new_options_json = (
            json.dumps(cleaned["options"]) if "options" in cleaned and cleaned["options"] is not None else (
                None if "options" in cleaned else existing["options_json"]
            )
        )
        conn.execute(
            """
            UPDATE question_bank
            SET subject = ?,
                topic = ?,
                question_type = ?,
                difficulty = ?,
                question_text = ?,
                options_json = ?,
                correct_answer = ?,
                marks = ?,
                explanation = ?,
                is_active = ?,
                version = ?,
                updated_at = ?
            WHERE id = ?;
            """,
            (
                cleaned.get("subject", existing["subject"]),
                cleaned.get("topic", existing["topic"]),
                cleaned.get("question_type", existing["question_type"]),
                cleaned.get("difficulty", existing["difficulty"]),
                cleaned.get("question_text", existing["question_text"]),
                new_options_json,
                cleaned.get("correct_answer", existing["correct_answer"]),
                cleaned.get("marks", existing["marks"]),
                cleaned.get("explanation", existing["explanation"]),
                cleaned.get("is_active", existing["is_active"]),
                new_version,
                now_iso,
                question_id,
            ),
        )
        updated = conn.execute("SELECT * FROM question_bank WHERE id = ?;", (question_id,)).fetchone()
        return serialize_question(updated, include_answer_key=True)
