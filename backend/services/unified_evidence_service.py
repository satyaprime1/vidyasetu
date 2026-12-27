"""Round 11 Unified Learning Evidence Service aggregating Rounds 1-11 SQLite sources."""

from __future__ import annotations

import csv
import io
import json
from typing import Any

from config import Config
from database import db_session
from services.learner_evidence_service import (
    SUPPORTED_EVIDENCE_TYPES,
    LearnerEvidenceError,
    _normalize_date_bound,
    _normalize_timestamp_key,
    _within_date_bounds,
    query_learner_evidence,
)

ROUND11_EXTRA_EVIDENCE_TYPES = (
    {
        "evidence_type": "assessment_attempt",
        "source_table": "assessment_attempts",
        "source_module": "assessments",
        "description": "Written and formal examination/assessment attempts with evaluation status.",
        "supports_lesson_filter": False,
        "supports_subject_filter": True,
    },
    {
        "evidence_type": "multimodal_activity",
        "source_table": "multimodal_activities",
        "source_module": "multimodal",
        "description": "Interactive multimodal learning studio activities.",
        "supports_lesson_filter": True,
        "supports_subject_filter": False,
    },
    {
        "evidence_type": "journey_activity",
        "source_table": "learning_journey_activities",
        "source_module": "learning_journeys",
        "description": "Ordered learning journey activity completions and outcomes.",
        "supports_lesson_filter": True,
        "supports_subject_filter": False,
    },
    {
        "evidence_type": "peer_teaching",
        "source_table": "peer_teaching_sessions",
        "source_module": "collaboration",
        "description": "Peer teaching participation records as teacher or learner.",
        "supports_lesson_filter": True,
        "supports_subject_filter": False,
    },
    {
        "evidence_type": "socratic_discussion",
        "source_table": "socratic_discussion_messages",
        "source_module": "collaboration",
        "description": "Socratic discussion contributions and guided dialogue participation.",
        "supports_lesson_filter": True,
        "supports_subject_filter": False,
    },
    {
        "evidence_type": "competency_evidence",
        "source_table": "competency_evidence",
        "source_module": "competency_intelligence",
        "description": "Provenance-linked competency evidence records.",
        "supports_lesson_filter": True,
        "supports_subject_filter": False,
    },
)

ALL_EVIDENCE_SOURCES = tuple(
    {**item, "source_module": item.get("source_module", item["source_table"])}
    for item in SUPPORTED_EVIDENCE_TYPES
) + ROUND11_EXTRA_EVIDENCE_TYPES

VALID_UNIFIED_TYPES = frozenset(item["evidence_type"] for item in ALL_EVIDENCE_SOURCES)
VALID_UNIFIED_TABLES = frozenset(item["source_table"] for item in ALL_EVIDENCE_SOURCES)


def list_all_evidence_sources() -> list[dict[str, Any]]:
    """Return all 13 unified learning evidence sources."""
    return [dict(item) for item in ALL_EVIDENCE_SOURCES]


def _load_json(raw: str | None, fallback: Any) -> Any:
    if not raw:
        return fallback
    try:
        return json.loads(raw)
    except (TypeError, ValueError):
        return fallback


def _fetch_assessment_attempt_evidence(conn, student_id: str, filters: dict[str, Any]) -> list[dict[str, Any]]:
    clauses = ["aa.student_id = ?"]
    params: list[Any] = [student_id]
    if filters["subject"]:
        clauses.append("LOWER(COALESCE(a.subject, '')) = LOWER(?)")
        params.append(filters["subject"])

    rows = conn.execute(
        f"""
        SELECT
            aa.id, aa.student_id, aa.assessment_id, aa.status, aa.awarded_marks, aa.max_marks,
            aa.percentage, aa.submitted_at, aa.published_at, aa.updated_at, aa.created_at,
            a.title AS assessment_title, a.subject AS subject, a.topic AS assessment_topic
        FROM assessment_attempts aa
        JOIN assessments a ON a.id = aa.assessment_id
        WHERE {' AND '.join(clauses)}
        """,
        tuple(params),
    ).fetchall()

    items: list[dict[str, Any]] = []
    for row in rows:
        occurred = row["published_at"] or row["submitted_at"] or row["updated_at"] or row["created_at"]
        if not _within_date_bounds(occurred, filters["start_date"], filters["end_date"]):
            continue
        is_verified = row["status"] in {"evaluated", "published"}
        items.append(
            {
                "evidence_id": f"assessment_attempts:{row['id']}",
                "student_id": row["student_id"],
                "evidence_type": "assessment_attempt",
                "source_table": "assessment_attempts",
                "source_module": "assessments",
                "source_id": row["id"],
                "lesson_id": None,
                "assessment_id": row["assessment_id"],
                "subject": row["subject"],
                "topic": row["assessment_topic"] or row["assessment_title"],
                "occurred_at": occurred,
                "status": row["status"],
                "verification_status": "verified" if is_verified else "pending",
                "score_percent": row["percentage"],
                "summary": f"Assessment '{row['assessment_title']}' ({row['status']}).",
                "metadata": {
                    "assessment_id": row["assessment_id"],
                    "assessment_title": row["assessment_title"],
                    "awarded_marks": row["awarded_marks"],
                    "max_marks": row["max_marks"],
                },
            }
        )
    return items


def _fetch_multimodal_activity_evidence(conn, student_id: str, filters: dict[str, Any]) -> list[dict[str, Any]]:
    clauses = ["ma.student_id = ?"]
    params: list[Any] = [student_id]
    if filters["lesson_id"] is not None:
        clauses.append("ma.lesson_id = ?")
        params.append(filters["lesson_id"])

    rows = conn.execute(
        f"""
        SELECT
            ma.id, ma.student_id, ma.package_id, ma.lesson_id, ma.activity_type,
            ma.completion_status, ma.score_percent, ma.client_timestamp, ma.created_at,
            l.subject AS subject, l.title AS lesson_title
        FROM multimodal_activities ma
        LEFT JOIN lessons l ON l.id = ma.lesson_id
        WHERE {' AND '.join(clauses)}
        """,
        tuple(params),
    ).fetchall()

    items: list[dict[str, Any]] = []
    for row in rows:
        if filters["subject"] and (row["subject"] or "").lower() != filters["subject"].lower():
            continue
        occurred = row["client_timestamp"] or row["created_at"]
        if not _within_date_bounds(occurred, filters["start_date"], filters["end_date"]):
            continue
        items.append(
            {
                "evidence_id": f"multimodal_activities:{row['id']}",
                "student_id": row["student_id"],
                "evidence_type": "multimodal_activity",
                "source_table": "multimodal_activities",
                "source_module": "multimodal",
                "source_id": row["id"],
                "lesson_id": row["lesson_id"],
                "assessment_id": None,
                "subject": row["subject"],
                "topic": row["lesson_title"] or row["activity_type"],
                "occurred_at": occurred,
                "status": row["completion_status"],
                "verification_status": "verified" if row["completion_status"] == "completed" else "recorded",
                "score_percent": row["score_percent"],
                "summary": f"Multimodal activity '{row['activity_type']}' ({row['completion_status']}).",
                "metadata": {"package_id": row["package_id"], "activity_type": row["activity_type"]},
            }
        )
    return items


def _fetch_journey_activity_evidence(conn, student_id: str, filters: dict[str, Any]) -> list[dict[str, Any]]:
    clauses = ["ja.student_id = ?"]
    params: list[Any] = [student_id]
    if filters["lesson_id"] is not None:
        clauses.append("ja.lesson_id = ?")
        params.append(filters["lesson_id"])

    rows = conn.execute(
        f"""
        SELECT
            ja.id, ja.journey_id, ja.student_id, ja.activity_type, ja.title,
            ja.lesson_id, ja.assessment_id, ja.status, ja.started_at, ja.completed_at,
            ja.updated_at, ja.created_at, l.subject AS subject
        FROM learning_journey_activities ja
        LEFT JOIN lessons l ON l.id = ja.lesson_id
        WHERE {' AND '.join(clauses)}
        """,
        tuple(params),
    ).fetchall()

    items: list[dict[str, Any]] = []
    for row in rows:
        if filters["subject"] and (row["subject"] or "").lower() != filters["subject"].lower():
            continue
        occurred = row["completed_at"] or row["started_at"] or row["updated_at"] or row["created_at"]
        if not _within_date_bounds(occurred, filters["start_date"], filters["end_date"]):
            continue
        items.append(
            {
                "evidence_id": f"learning_journey_activities:{row['id']}",
                "student_id": row["student_id"],
                "evidence_type": "journey_activity",
                "source_table": "learning_journey_activities",
                "source_module": "learning_journeys",
                "source_id": row["id"],
                "lesson_id": row["lesson_id"],
                "assessment_id": row["assessment_id"],
                "subject": row["subject"],
                "topic": row["title"],
                "occurred_at": occurred,
                "status": row["status"],
                "verification_status": "verified" if row["status"] == "completed" else "recorded",
                "score_percent": None,
                "summary": f"Journey activity '{row['title']}' ({row['activity_type']}, {row['status']}).",
                "metadata": {"journey_id": row["journey_id"], "activity_type": row["activity_type"]},
            }
        )
    return items


def _fetch_peer_teaching_evidence(conn, student_id: str, filters: dict[str, Any]) -> list[dict[str, Any]]:
    clauses = ["(pt.teacher_student_id = ? OR pt.learner_student_id = ?)"]
    params: list[Any] = [student_id, student_id]
    if filters["lesson_id"] is not None:
        clauses.append("pt.lesson_id = ?")
        params.append(filters["lesson_id"])

    rows = conn.execute(
        f"""
        SELECT
            pt.*, l.subject AS subject
        FROM peer_teaching_sessions pt
        LEFT JOIN lessons l ON l.id = pt.lesson_id
        WHERE {' AND '.join(clauses)}
        """,
        tuple(params),
    ).fetchall()

    items: list[dict[str, Any]] = []
    for row in rows:
        if filters["subject"] and (row["subject"] or "").lower() != filters["subject"].lower():
            continue
        occurred = row["completed_at"] or row["scheduled_at"] or row["updated_at"] or row["created_at"]
        if not _within_date_bounds(occurred, filters["start_date"], filters["end_date"]):
            continue
        role = "teacher" if row["teacher_student_id"] == student_id else "learner"
        items.append(
            {
                "evidence_id": f"peer_teaching_sessions:{row['id']}",
                "student_id": student_id,
                "evidence_type": "peer_teaching",
                "source_table": "peer_teaching_sessions",
                "source_module": "collaboration",
                "source_id": row["id"],
                "lesson_id": row["lesson_id"],
                "assessment_id": None,
                "subject": row["subject"],
                "topic": row["topic"] or "Peer Teaching",
                "occurred_at": occurred,
                "status": row["status"],
                "verification_status": "recorded",
                "score_percent": None,
                "summary": f"Peer teaching session ({role}, {row['status']}).",
                "metadata": {
                    "session_code": row["session_code"],
                    "group_id": row["group_id"],
                    "participation_role": role,
                    "proves_mastery": False,
                },
            }
        )
    return items


def _fetch_socratic_discussion_evidence(conn, student_id: str, filters: dict[str, Any]) -> list[dict[str, Any]]:
    clauses = ["m.sender_id = ?", "m.moderation_status != 'hidden'"]
    params: list[Any] = [student_id]
    if filters["lesson_id"] is not None:
        clauses.append("d.lesson_id = ?")
        params.append(filters["lesson_id"])

    rows = conn.execute(
        f"""
        SELECT
            m.id, m.discussion_id, m.sender_id, m.sender_role, m.created_at,
            d.title AS discussion_title, d.topic, d.lesson_id, d.group_id, l.subject AS subject
        FROM socratic_discussion_messages m
        JOIN socratic_discussions d ON d.id = m.discussion_id
        LEFT JOIN lessons l ON l.id = d.lesson_id
        WHERE {' AND '.join(clauses)}
        """,
        tuple(params),
    ).fetchall()

    items: list[dict[str, Any]] = []
    for row in rows:
        if filters["subject"] and (row["subject"] or "").lower() != filters["subject"].lower():
            continue
        occurred = row["created_at"]
        if not _within_date_bounds(occurred, filters["start_date"], filters["end_date"]):
            continue
        items.append(
            {
                "evidence_id": f"socratic_discussion_messages:{row['id']}",
                "student_id": row["sender_id"],
                "evidence_type": "socratic_discussion",
                "source_table": "socratic_discussion_messages",
                "source_module": "collaboration",
                "source_id": row["id"],
                "lesson_id": row["lesson_id"],
                "assessment_id": None,
                "subject": row["subject"],
                "topic": row["topic"] or row["discussion_title"],
                "occurred_at": occurred,
                "status": "participated",
                "verification_status": "recorded",
                "score_percent": None,
                "summary": f"Socratic discussion contribution in '{row['discussion_title']}'.",
                "metadata": {
                    "discussion_id": row["discussion_id"],
                    "group_id": row["group_id"],
                    "sender_role": row["sender_role"],
                },
            }
        )
    return items


def _fetch_competency_evidence_items(conn, student_id: str, filters: dict[str, Any]) -> list[dict[str, Any]]:
    clauses = ["ce.student_id = ?"]
    params: list[Any] = [student_id]
    if filters["lesson_id"] is not None:
        clauses.append("ce.lesson_id = ?")
        params.append(filters["lesson_id"])

    rows = conn.execute(
        f"""
        SELECT ce.*, l.subject AS subject
        FROM competency_evidence ce
        LEFT JOIN lessons l ON l.id = ce.lesson_id
        WHERE {' AND '.join(clauses)}
        """,
        tuple(params),
    ).fetchall()

    items: list[dict[str, Any]] = []
    for row in rows:
        if filters["subject"] and (row["subject"] or "").lower() != filters["subject"].lower():
            continue
        occurred = row["verified_at"] or row["recorded_at"]
        if not _within_date_bounds(occurred, filters["start_date"], filters["end_date"]):
            continue
        items.append(
            {
                "evidence_id": f"competency_evidence:{row['id']}",
                "evidence_uid": row["evidence_uid"],
                "student_id": row["student_id"],
                "evidence_type": "competency_evidence",
                "source_table": "competency_evidence",
                "source_module": row["source_module"],
                "source_id": row["id"],
                "source_record_id": row["source_record_id"],
                "lesson_id": row["lesson_id"],
                "assessment_id": row["assessment_id"],
                "subject": row["subject"],
                "topic": row["competency_name"],
                "occurred_at": occurred,
                "status": row["verification_status"],
                "verification_status": row["verification_status"],
                "score_percent": None,
                "summary": f"Competency '{row['competency_code']}' ({row['verification_status']}).",
                "metadata": {
                    "competency_code": row["competency_code"],
                    "competency_name": row["competency_name"],
                    "details": _load_json(row["metadata_json"], {}),
                },
            }
        )
    return items


def query_unified_learning_evidence(
    student_id: str,
    *,
    db_path: str | None = None,
    page: int = 1,
    limit: int = 20,
    evidence_type: str | None = None,
    source_table: str | None = None,
    verification_status: str | None = None,
    lesson_id: int | None = None,
    subject: str | None = None,
    topic: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    sort_order: str = "desc",
    include_recommendations: bool = False,
) -> dict[str, Any]:
    """Query unified Round 1-11 learning evidence across all 13 backend sources."""
    target_db = db_path or Config.DATABASE_PATH
    if evidence_type is not None and evidence_type not in VALID_UNIFIED_TYPES:
        raise LearnerEvidenceError(
            f"Unsupported evidence_type '{evidence_type}'. Must be one of {sorted(VALID_UNIFIED_TYPES)}.",
            400,
        )
    if source_table is not None and source_table not in VALID_UNIFIED_TABLES:
        raise LearnerEvidenceError(
            f"Unsupported source_table '{source_table}'. Must be one of {sorted(VALID_UNIFIED_TABLES)}.",
            400,
        )
    if sort_order not in ("asc", "desc"):
        raise LearnerEvidenceError("'sort_order' must be 'asc' or 'desc'", 400)

    start_bound = _normalize_date_bound(start_date, "start_date", is_end=False)
    end_bound = _normalize_date_bound(end_date, "end_date", is_end=True)
    filters = {
        "evidence_type": evidence_type,
        "source_table": source_table,
        "lesson_id": lesson_id,
        "subject": subject,
        "start_date": start_bound,
        "end_date": end_bound,
        "sort_order": sort_order,
    }

    core_types = frozenset(item["evidence_type"] for item in SUPPORTED_EVIDENCE_TYPES)
    core_tables = frozenset(item["source_table"] for item in SUPPORTED_EVIDENCE_TYPES)

    all_items: list[dict[str, Any]] = []
    if (evidence_type is None or evidence_type in core_types) and (
        source_table is None or source_table in core_tables
    ):
        core_res = query_learner_evidence(
            target_db,
            student_id,
            page=1,
            limit=5000,
            evidence_type=evidence_type,
            source_table=source_table,
            lesson_id=lesson_id,
            subject=subject,
            start_date=start_date,
            end_date=end_date,
            sort_order=sort_order,
            include_recommendations=include_recommendations,
        )
        for item in core_res["evidence"]:
            enriched = dict(item)
            enriched.setdefault("source_module", enriched.get("source_table"))
            enriched.setdefault(
                "verification_status",
                "verified" if enriched.get("evidence_type") == "quiz_attempt" else "recorded",
            )
            all_items.append(enriched)

    adapter_map = (
        ("assessment_attempt", "assessment_attempts", _fetch_assessment_attempt_evidence),
        ("multimodal_activity", "multimodal_activities", _fetch_multimodal_activity_evidence),
        ("journey_activity", "learning_journey_activities", _fetch_journey_activity_evidence),
        ("peer_teaching", "peer_teaching_sessions", _fetch_peer_teaching_evidence),
        ("socratic_discussion", "socratic_discussion_messages", _fetch_socratic_discussion_evidence),
        ("competency_evidence", "competency_evidence", _fetch_competency_evidence_items),
    )

    with db_session(target_db) as conn:
        for ev_type, src_table, fetcher in adapter_map:
            if evidence_type is not None and evidence_type != ev_type:
                continue
            if source_table is not None and source_table != src_table:
                continue
            all_items.extend(fetcher(conn, student_id, filters))

    if verification_status is not None:
        all_items = [i for i in all_items if i.get("verification_status") == verification_status]
    if topic is not None:
        needle = topic.strip().lower()
        all_items = [i for i in all_items if needle in (i.get("topic") or "").lower()]

    # Deduplicate by evidence_id while preserving provenance
    seen: set[str] = set()
    deduped: list[dict[str, Any]] = []
    for item in all_items:
        eid = item["evidence_id"]
        if eid not in seen:
            seen.add(eid)
            deduped.append(item)

    deduped.sort(
        key=lambda item: (_normalize_timestamp_key(item.get("occurred_at")), item["evidence_id"]),
        reverse=(sort_order == "desc"),
    )

    total_records = len(deduped)
    total_pages = (total_records + limit - 1) // limit if total_records > 0 else 0
    offset = (page - 1) * limit
    paged = deduped[offset : offset + limit]

    return {
        "student_id": student_id,
        "filters": {
            "evidence_type": evidence_type,
            "source_table": source_table,
            "verification_status": verification_status,
            "lesson_id": lesson_id,
            "subject": subject,
            "topic": topic,
            "start_date": start_date,
            "end_date": end_date,
            "sort_order": sort_order,
        },
        "pagination": {
            "current_page": page,
            "page_size": limit,
            "total_records": total_records,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_previous": page > 1 and total_pages > 0,
        },
        "evidence": paged,
    }


def get_unified_evidence_summary(
    student_id: str,
    *,
    db_path: str | None = None,
) -> dict[str, Any]:
    """Return per-source and per-verification-status counts across all 13 unified sources."""
    res = query_unified_learning_evidence(
        student_id,
        db_path=db_path,
        page=1,
        limit=5000,
    )
    by_type: dict[str, int] = {}
    by_source: dict[str, int] = {}
    by_verification_status: dict[str, int] = {}
    for item in res["evidence"]:
        etype = item.get("evidence_type") or "unknown"
        stable = item.get("source_table") or "unknown"
        vstatus = item.get("verification_status") or "recorded"
        by_type[etype] = by_type.get(etype, 0) + 1
        by_source[stable] = by_source.get(stable, 0) + 1
        by_verification_status[vstatus] = by_verification_status.get(vstatus, 0) + 1

    return {
        "student_id": student_id,
        "total_records": res["pagination"]["total_records"],
        "by_evidence_type": by_type,
        "by_source_table": by_source,
        "by_verification_status": by_verification_status,
    }


def _safe_csv_cell(value: Any) -> str:
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + text
    return text


def export_unified_learning_evidence(
    student_id: str,
    *,
    export_format: str = "json",
    db_path: str | None = None,
    evidence_type: str | None = None,
    verification_status: str | None = None,
    subject: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict[str, Any]:
    """Export filtered unified learning evidence as JSON payload or sanitized CSV text."""
    fmt = (export_format or "json").strip().lower()
    if fmt not in {"json", "csv"}:
        raise LearnerEvidenceError("Query parameter 'format' must be 'json' or 'csv'.", 400)

    res = query_unified_learning_evidence(
        student_id,
        db_path=db_path,
        page=1,
        limit=5000,
        evidence_type=evidence_type,
        verification_status=verification_status,
        subject=subject,
        start_date=start_date,
        end_date=end_date,
    )
    items = res["evidence"]
    if fmt == "json":
        return {
            "format": "json",
            "student_id": student_id,
            "total_records": len(items),
            "filters": res["filters"],
            "evidence": items,
        }

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "evidence_id",
            "student_id",
            "evidence_type",
            "source_module",
            "source_table",
            "source_id",
            "subject",
            "topic",
            "status",
            "verification_status",
            "score_percent",
            "occurred_at",
            "summary",
        ]
    )
    for item in items:
        writer.writerow(
            [
                _safe_csv_cell(item.get("evidence_id")),
                _safe_csv_cell(item.get("student_id")),
                _safe_csv_cell(item.get("evidence_type")),
                _safe_csv_cell(item.get("source_module")),
                _safe_csv_cell(item.get("source_table")),
                _safe_csv_cell(item.get("source_id")),
                _safe_csv_cell(item.get("subject")),
                _safe_csv_cell(item.get("topic")),
                _safe_csv_cell(item.get("status")),
                _safe_csv_cell(item.get("verification_status")),
                _safe_csv_cell(item.get("score_percent")),
                _safe_csv_cell(item.get("occurred_at")),
                _safe_csv_cell(item.get("summary")),
            ]
        )
    return {
        "format": "csv",
        "student_id": student_id,
        "total_records": len(items),
        "csv_content": buf.getvalue(),
    }
