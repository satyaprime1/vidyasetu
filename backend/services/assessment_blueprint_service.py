"""Assessment Blueprint validation and deterministic question selection service."""

from services.question_bank_service import (
    VALID_DIFFICULTIES,
    VALID_QUESTION_TYPES,
    AssessmentDomainError,
)


def select_questions_for_blueprint(conn, subject, blueprint):
    """Deterministically select active questions matching blueprint rules or fail fast."""
    if not isinstance(blueprint, dict):
        raise AssessmentDomainError("'blueprint' must be an object", 400, "invalid_blueprint")

    topic = blueprint.get("topic")
    if topic is not None and (not isinstance(topic, str) or not topic.strip()):
        raise AssessmentDomainError("'blueprint.topic' must be a non-empty string", 400, "invalid_blueprint")

    diff_dist = blueprint.get("difficulty_distribution")
    if diff_dist is not None:
        if not isinstance(diff_dist, dict) or not diff_dist:
            raise AssessmentDomainError(
                "'blueprint.difficulty_distribution' must be a non-empty object",
                400,
                "invalid_blueprint",
            )
        selected_rows = []
        seen_ids = set()
        for diff_key, count in diff_dist.items():
            d_clean = str(diff_key).strip().lower()
            if d_clean not in VALID_DIFFICULTIES:
                raise AssessmentDomainError(
                    f"Invalid difficulty '{diff_key}' in blueprint", 400, "invalid_blueprint"
                )
            if isinstance(count, bool) or not isinstance(count, int) or count < 0:
                raise AssessmentDomainError(
                    f"Question count for '{diff_key}' must be a non-negative integer",
                    400,
                    "invalid_blueprint",
                )
            if count == 0:
                continue
            clauses = ["is_active = 1", "LOWER(subject) = LOWER(?)", "difficulty = ?"]
            params = [subject, d_clean]
            if topic:
                clauses.append("LOWER(topic) = LOWER(?)")
                params.append(topic.strip())
            q_types = blueprint.get("question_types")
            if q_types is not None:
                if not isinstance(q_types, list) or not q_types or not all(
                    isinstance(t, str) and t.strip().lower() in VALID_QUESTION_TYPES for t in q_types
                ):
                    raise AssessmentDomainError("Invalid 'blueprint.question_types'", 400, "invalid_blueprint")
                placeholders = ",".join("?" for _ in q_types)
                clauses.append(f"question_type IN ({placeholders})")
                params.extend(t.strip().lower() for t in q_types)

            rows = conn.execute(
                f"SELECT * FROM question_bank WHERE {' AND '.join(clauses)} ORDER BY id ASC LIMIT ?;",
                [*params, count],
            ).fetchall()
            if len(rows) < count:
                raise AssessmentDomainError(
                    f"Insufficient '{d_clean}' questions in question bank: requested {count}, available {len(rows)}",
                    400,
                    "blueprint_unfulfillable",
                )
            for row in rows:
                if row["id"] not in seen_ids:
                    seen_ids.add(row["id"])
                    selected_rows.append(row)
        if not selected_rows:
            raise AssessmentDomainError("Blueprint must select at least 1 question", 400, "invalid_blueprint")
        return selected_rows

    total_q = blueprint.get("total_questions")
    if isinstance(total_q, bool) or not isinstance(total_q, int) or total_q < 1:
        raise AssessmentDomainError(
            "'blueprint' must provide 'difficulty_distribution' or positive 'total_questions'",
            400,
            "invalid_blueprint",
        )
    clauses = ["is_active = 1", "LOWER(subject) = LOWER(?)"]
    params = [subject]
    if topic:
        clauses.append("LOWER(topic) = LOWER(?)")
        params.append(topic.strip())
    rows = conn.execute(
        f"SELECT * FROM question_bank WHERE {' AND '.join(clauses)} ORDER BY id ASC LIMIT ?;",
        [*params, total_q],
    ).fetchall()
    if len(rows) < total_q:
        raise AssessmentDomainError(
            f"Insufficient questions in question bank: requested {total_q}, available {len(rows)}",
            400,
            "blueprint_unfulfillable",
        )
    return rows
