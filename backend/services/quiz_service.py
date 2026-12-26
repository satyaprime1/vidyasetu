"""Quiz management and attempt history service for VidyaSetu."""

import json

VALID_QUESTION_TYPES = {"mcq", "multiple_choice", "true_false"}
VALID_DIFFICULTIES = {"easy", "medium", "hard"}


def validate_generated_quiz_payload(data):
    """Validate AI-generated quiz structure before storing in SQLite."""
    lesson_id = data.get("lesson_id")
    if isinstance(lesson_id, bool) or not isinstance(lesson_id, int) or lesson_id <= 0:
        return None, "'lesson_id' must be a positive integer"

    title = data.get("title")
    if title is not None and (not isinstance(title, str) or not title.strip()):
        return None, "'title' must be a non-empty string if provided"

    subject = data.get("subject", data.get("topic"))
    if subject is not None and (not isinstance(subject, str) or not subject.strip()):
        return None, "'subject' must be a non-empty string if provided"

    difficulty = data.get("difficulty")
    if difficulty is not None:
        if not isinstance(difficulty, str) or difficulty.strip().lower() not in VALID_DIFFICULTIES:
            return None, "'difficulty' must be one of: easy, medium, hard"
        difficulty = difficulty.strip().lower()

    raw_questions = data.get("questions")
    if not isinstance(raw_questions, list) or len(raw_questions) == 0:
        return None, "'questions' must be a non-empty list"

    validated_questions = []
    for idx, q in enumerate(raw_questions):
        if not isinstance(q, dict):
            return None, f"Question at index {idx} must be an object"

        q_text = q.get("question_text")
        if not isinstance(q_text, str) or not q_text.strip():
            return None, f"Question {idx}: 'question_text' must be a non-empty string"

        q_type = q.get("question_type", "mcq")
        if not isinstance(q_type, str) or q_type.strip().lower() not in VALID_QUESTION_TYPES:
            return None, (
                f"Question {idx}: 'question_type' must be one of: "
                f"{', '.join(sorted(VALID_QUESTION_TYPES))}"
            )
        q_type = q_type.strip().lower()

        options = q.get("options")
        if not isinstance(options, list) or len(options) < 2:
            return None, f"Question {idx}: 'options' must be a list of at least 2 options"

        cleaned_options = []
        for opt in options:
            if not isinstance(opt, str) or not opt.strip():
                return None, f"Question {idx}: each option must be a non-empty string"
            cleaned_options.append(opt.strip())
        if len(set(cleaned_options)) != len(cleaned_options):
            return None, f"Question {idx}: 'options' must not contain duplicates"

        correct = q.get("correct_answer", q.get("correct_option"))
        if not isinstance(correct, str) or correct.strip() not in cleaned_options:
            return None, f"Question {idx}: 'correct_answer' must match one of the options"

        explanation = q.get("explanation")
        if explanation is not None and (not isinstance(explanation, str) or not explanation.strip()):
            return None, f"Question {idx}: 'explanation' must be a non-empty string if provided"

        validated_questions.append(
            {
                "question_text": q_text.strip(),
                "question_type": q_type,
                "options": cleaned_options,
                "correct_option": correct.strip(),
                "explanation": explanation.strip() if explanation else None,
            }
        )

    return {
        "lesson_id": lesson_id,
        "title": title.strip() if title else None,
        "subject": subject.strip() if subject else None,
        "difficulty": difficulty,
        "questions": validated_questions,
    }, None


def persist_generated_quiz(conn, validated):
    """Store or replace a lesson's AI-generated quiz and questions inside a transaction."""
    lesson = conn.execute(
        "SELECT id, title, subject FROM lessons WHERE id = ?;",
        (validated["lesson_id"],),
    ).fetchone()
    if lesson is None:
        return None, "Referenced lesson does not exist"

    quiz_title = validated["title"] or f"{lesson['title']} Quiz"
    quiz_subject = validated["subject"] or lesson["subject"]

    existing_quiz = conn.execute(
        "SELECT id FROM quizzes WHERE lesson_id = ?;",
        (validated["lesson_id"],),
    ).fetchone()

    if existing_quiz is not None:
        quiz_id = existing_quiz["id"]
        conn.execute(
            "UPDATE quizzes SET title = ?, subject = ?, difficulty = ?, source = 'ai', "
            "updated_at = CURRENT_TIMESTAMP WHERE id = ?;",
            (quiz_title, quiz_subject, validated["difficulty"], quiz_id),
        )
        conn.execute("DELETE FROM quiz_questions WHERE quiz_id = ?;", (quiz_id,))
    else:
        cursor = conn.execute(
            "INSERT INTO quizzes (lesson_id, title, subject, difficulty, source) "
            "VALUES (?, ?, ?, ?, 'ai');",
            (validated["lesson_id"], quiz_title, quiz_subject, validated["difficulty"]),
        )
        quiz_id = cursor.lastrowid

    public_questions = []
    for q in validated["questions"]:
        q_cur = conn.execute(
            """
            INSERT INTO quiz_questions (
                quiz_id, question_text, question_type, options_json, correct_option, explanation
            )
            VALUES (?, ?, ?, ?, ?, ?);
            """,
            (
                quiz_id,
                q["question_text"],
                q["question_type"],
                json.dumps(q["options"]),
                q["correct_option"],
                q["explanation"],
            ),
        )
        public_questions.append(
            {
                "id": q_cur.lastrowid,
                "question_text": q["question_text"],
                "question_type": q["question_type"],
                "options": q["options"],
            }
        )

    return {
        "quiz_id": quiz_id,
        "lesson_id": validated["lesson_id"],
        "title": quiz_title,
        "subject": quiz_subject,
        "difficulty": validated["difficulty"],
        "question_count": len(public_questions),
        "questions": public_questions,
    }, None


def fetch_quiz_attempt_history(conn, student_id, lesson_id=None):
    """Retrieve student quiz attempt history with correct/incorrect counts and topic summary."""
    query = """
        SELECT
            qa.id AS attempt_id,
            qa.quiz_id,
            qa.lesson_id,
            l.title AS lesson_title,
            l.subject,
            qa.score,
            qa.total_questions,
            ROUND((qa.score * 100.0) / qa.total_questions, 2) AS percentage,
            qa.attempted_at
        FROM quiz_attempts qa
        JOIN lessons l ON l.id = qa.lesson_id
        WHERE qa.student_id = ? AND qa.total_questions > 0
    """
    params = [student_id]
    if lesson_id is not None:
        query += " AND qa.lesson_id = ?"
        params.append(lesson_id)
    query += " ORDER BY qa.attempted_at DESC, qa.id DESC;"

    rows = conn.execute(query, params).fetchall()
    attempts = []
    topic_agg = {}

    for row in rows:
        correct_count = row["score"]
        incorrect_count = max(0, row["total_questions"] - row["score"])
        attempts.append(
            {
                "attempt_id": row["attempt_id"],
                "quiz_id": row["quiz_id"],
                "lesson_id": row["lesson_id"],
                "lesson_title": row["lesson_title"],
                "subject": row["subject"],
                "score": row["score"],
                "total_questions": row["total_questions"],
                "correct_count": correct_count,
                "incorrect_count": incorrect_count,
                "percentage": float(row["percentage"]),
                "attempted_at": row["attempted_at"],
            }
        )
        subj = row["subject"]
        if subj not in topic_agg:
            topic_agg[subj] = {"subject": subj, "attempts": 0, "sum_pct": 0.0}
        topic_agg[subj]["attempts"] += 1
        topic_agg[subj]["sum_pct"] += float(row["percentage"])

    topic_results = [
        {
            "subject": s,
            "attempts": d["attempts"],
            "average_score": round(d["sum_pct"] / d["attempts"], 2),
        }
        for s, d in sorted(topic_agg.items())
    ]

    return {"attempts": attempts, "topic_results": topic_results}
