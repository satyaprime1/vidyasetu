"""Feature A — Optimised Unified Learner State Engine for VidyaSetu Round 10."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any

from ai.cognitive_engine.concept_graph import ConceptGraph, build_class8_curriculum_graph
from ai.competency_passport.passport_engine import CompetencyPassportEngine
from ai.exam_intelligence.engine import ExamReadinessEngine
from ai.misconceptions.misconception_detector import detect_misconceptions
from ai.project_learning.engine import ProjectMentorEngine
from ai.retention_engine.engine import RetentionIntelligenceEngine

DEFAULT_STALE_DAYS = 30


def _parse_iso_dt(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if not isinstance(value, str) or not value.strip():
        return None
    raw = value.strip().replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(raw)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _dedupe_exact_records(records: list[dict[str, Any]] | None) -> tuple[list[dict[str, Any]], int]:
    """Prevent duplicate evidence records (e.g., repeated quiz/revision payloads)."""
    if not records:
        return [], 0
    seen: set[str] = set()
    unique: list[dict[str, Any]] = []
    removed = 0
    for rec in records:
        if not isinstance(rec, dict):
            continue
        sig = json.dumps(rec, sort_keys=True, default=str)
        if sig in seen:
            removed += 1
            continue
        seen.add(sig)
        unique.append(rec)
    return unique, removed


def _dedupe_latest_observations(
    records: list[dict[str, Any]] | None,
    key_field: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Prevent conflicting learner-state updates by preferring latest timestamped records."""
    if not records:
        return [], []

    kept: dict[str, tuple[datetime | None, int, dict[str, Any]]] = {}
    passthrough: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = []

    for idx, rec in enumerate(records):
        if not isinstance(rec, dict):
            continue
        key = str(rec.get(key_field) or "").strip()
        if not key:
            passthrough.append(rec)
            continue
        ts = _parse_iso_dt(rec.get("timestamp") or rec.get("updated_at") or rec.get("completed_at"))
        prev = kept.get(key)
        if prev is None:
            kept[key] = (ts, idx, rec)
            continue

        prev_ts, prev_idx, prev_rec = prev
        if prev_rec.get("status") != rec.get("status") or prev_rec.get("score") != rec.get("score"):
            conflicts.append(
                {
                    "key": key,
                    "field": key_field,
                    "previous_value": prev_rec.get("status", prev_rec.get("score")),
                    "new_value": rec.get("status", rec.get("score")),
                    "resolution": "kept_latest_timestamp" if ts and (not prev_ts or ts >= prev_ts) else "kept_existing",
                }
            )
        if ts is not None and (prev_ts is None or ts > prev_ts or (ts == prev_ts and idx > prev_idx)):
            kept[key] = (ts, idx, rec)
        elif ts is None and prev_ts is None and idx > prev_idx:
            kept[key] = (ts, idx, rec)

    ordered = [item[2] for item in sorted(kept.values(), key=lambda x: x[1])]
    return ordered + passthrough, conflicts


class UnifiedLearnerStateEngine:
    """Gathers latest relevant state across existing AI modules without duplicating profiles."""

    def __init__(
        self,
        *,
        graph: ConceptGraph | None = None,
        retention_engine: RetentionIntelligenceEngine | None = None,
        exam_engine: ExamReadinessEngine | None = None,
        project_engine: ProjectMentorEngine | None = None,
        passport_engine: CompetencyPassportEngine | None = None,
    ) -> None:
        self.graph = graph or build_class8_curriculum_graph()
        self.retention_engine = retention_engine or RetentionIntelligenceEngine(graph=self.graph)
        self.exam_engine = exam_engine or ExamReadinessEngine(graph=self.graph)
        self.project_engine = project_engine or ProjectMentorEngine(graph=self.graph)
        self.passport_engine = passport_engine or CompetencyPassportEngine()
        # Student-isolated state cache to avoid unnecessary repeated aggregation
        self._state_cache: dict[tuple[str, str], dict[str, Any]] = {}

    def _fingerprint(self, payload: dict[str, Any]) -> str:
        raw = json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()[:16]

    def build_state(
        self,
        *,
        student_id: str = "student",
        goals: list[dict[str, Any]] | None = None,
        progress_records: list[dict[str, Any]] | None = None,
        quiz_attempts: list[dict[str, Any]] | None = None,
        revision_history: list[dict[str, Any]] | None = None,
        mock_exam_history: list[dict[str, Any]] | None = None,
        confidence_records: list[dict[str, Any]] | None = None,
        project_milestones: list[dict[str, Any]] | None = None,
        lab_results: list[dict[str, Any]] | None = None,
        what_if_results: list[dict[str, Any]] | None = None,
        oral_viva_summaries: list[dict[str, Any]] | None = None,
        teach_back_results: list[dict[str, Any]] | None = None,
        student_text: str | None = None,
        preferences: dict[str, Any] | None = None,
        reference_time: datetime | str | None = None,
        stale_after_days: int = DEFAULT_STALE_DAYS,
        offline_mode: bool = True,
        use_cache: bool = True,
    ) -> dict[str, Any]:
        """Build a consistent, evidence-grounded learner state representation."""
        ref_dt = _parse_iso_dt(reference_time) or datetime.now(timezone.utc)
        cache_key = (
            student_id,
            self._fingerprint(
                {
                    "goals": goals,
                    "progress_records": progress_records,
                    "quiz_attempts": quiz_attempts,
                    "revision_history": revision_history,
                    "mock_exam_history": mock_exam_history,
                    "confidence_records": confidence_records,
                    "project_milestones": project_milestones,
                    "lab_results": lab_results,
                    "what_if_results": what_if_results,
                    "oral_viva_summaries": oral_viva_summaries,
                    "teach_back_results": teach_back_results,
                    "student_text": student_text,
                    "preferences": preferences,
                    "ref": ref_dt.date().isoformat() if reference_time is None else ref_dt.isoformat(),
                    "stale_after_days": stale_after_days,
                    "offline_mode": offline_mode,
                }
            ),
        )
        if use_cache and cache_key in self._state_cache:
            cached = dict(self._state_cache[cache_key])
            cached["state_cache_hit"] = True
            return cached

        prefs = dict(preferences or {})
        preferred_language = str(prefs.get("language") or "en")

        deduped_progress, progress_conflicts = _dedupe_latest_observations(progress_records, "lesson_id")
        valid_attempts, dup_attempts_removed = _dedupe_exact_records(quiz_attempts)
        valid_revisions, dup_revisions_removed = _dedupe_exact_records(revision_history)

        retention = self.retention_engine.run(
            quiz_attempts=valid_attempts,
            revision_history=valid_revisions,
            progress_records=deduped_progress,
            preferred_language=preferred_language,
            reference_time=ref_dt,
            offline_mode=offline_mode,
            include_active_recall=False,
        )

        exam = self.exam_engine.evaluate(
            quiz_attempts=valid_attempts,
            revision_history=valid_revisions,
            progress_records=deduped_progress,
            mock_exam_history=mock_exam_history,
            confidence_records=confidence_records,
            preferred_language=preferred_language,
            reference_time=ref_dt,
            offline_mode=offline_mode,
            include_mock_exam=False,
            precomputed_retention_result=retention,
        )

        incorrect_attempts = [
            att for att in valid_attempts if att.get("incorrect_topics") or att.get("wrong_answers")
        ]
        misconceptions = detect_misconceptions(
            student_text=student_text,
            incorrect_attempts=incorrect_attempts,
        )

        passport = self.passport_engine.generate_passport(
            student_id=student_id,
            quiz_attempts=valid_attempts,
            mock_exam_results=mock_exam_history,
            lab_results=lab_results,
            what_if_results=what_if_results,
            project_milestones=project_milestones,
            oral_viva_summaries=oral_viva_summaries,
            teach_back_results=teach_back_results,
            offline_mode=offline_mode,
        )

        longitudinal = retention["longitudinal_profile"]
        base_profile = longitudinal["base_learner_profile"]
        pred_by_topic = {
            p["topic"]: p for p in retention["retention_predictions"].get("predictions", [])
        }

        topic_mastery: dict[str, dict[str, Any]] = {}
        evidence_timestamps: dict[str, str | None] = {}
        insufficient_evidence_topics: list[str] = []
        outdated_topics: list[str] = []

        latest_topic_ts: dict[str, datetime] = {}
        observed_scores: dict[str, list[float]] = {}
        for rec in valid_attempts + valid_revisions:
            topic = str(rec.get("topic") or rec.get("lesson_id") or "").strip()
            ts = _parse_iso_dt(rec.get("timestamp") or rec.get("attempted_at") or rec.get("revised_at"))
            if topic and ts is not None:
                if topic not in latest_topic_ts or ts > latest_topic_ts[topic]:
                    latest_topic_ts[topic] = ts
        for att in valid_attempts:
            topic = str(att.get("topic") or att.get("lesson_id") or "").strip()
            sc, tot = att.get("score"), att.get("total_questions")
            if topic and isinstance(sc, (int, float)) and isinstance(tot, (int, float)) and tot > 0:
                observed_scores.setdefault(topic, []).append((float(sc) / float(tot)) * 100.0)

        for cp in longitudinal.get("concept_profiles", []):
            topic = cp["topic"]
            pred = pred_by_topic.get(topic, {})
            ts = latest_topic_ts.get(topic)
            ts_iso = ts.isoformat() if ts else None
            evidence_timestamps[topic] = ts_iso

            is_outdated = bool(ts is not None and (ref_dt - ts).days > stale_after_days)
            if is_outdated:
                outdated_topics.append(topic)
            if cp.get("state") == "insufficient_evidence":
                insufficient_evidence_topics.append(topic)

            obs_acc = cp.get("accuracy_percent")
            if obs_acc is None and observed_scores.get(topic):
                obs_acc = round(sum(observed_scores[topic]) / len(observed_scores[topic]), 2)

            topic_mastery[topic] = {
                "topic": topic,
                "observed": {
                    "accuracy_percent": obs_acc,
                    "attempt_count": cp.get("attempt_count", 0),
                    "revision_count": cp.get("revision_count", 0),
                    "last_evidence_timestamp": ts_iso,
                    "is_outdated": is_outdated,
                },
                "predicted": {
                    "longitudinal_state": cp.get("state"),
                    "forgetting_risk": pred.get("forgetting_risk"),
                    "predicted_retention_score": pred.get("predicted_retention"),
                },
            }

        completed_projects = [
            m for m in (project_milestones or [])
            if isinstance(m, dict) and str(m.get("status") or "").lower() == "completed"
        ]
        active_projects = [
            m for m in (project_milestones or [])
            if isinstance(m, dict) and str(m.get("status") or "").lower() != "completed"
        ]

        has_history = len(valid_attempts) > 0 or len(deduped_progress) > 0
        high_risk = retention["retention_predictions"].get("summary", {}).get("high_risk_topics", [])
        state_summary = (
            f"Topics tracked: {len(topic_mastery)}, Completed lessons: {len(base_profile.get('completed_lessons', []))}, "
            f"Misconceptions: {len(misconceptions)}, High forgetting-risk topics: {len(high_risk)}, "
            f"Outdated topics: {len(set(outdated_topics))}."
            if has_history
            else "No prior quiz or lesson progress recorded yet (cold start)."
        )

        result = {
            "student_id": student_id,
            "generated_at": ref_dt.isoformat(),
            "offline_mode": offline_mode,
            "gemini_called": False,
            "state_cache_hit": False,
            "state_summary": state_summary,
            "goals": [g for g in (goals or []) if isinstance(g, dict)],
            "completed_lessons": list(base_profile.get("completed_lessons", [])),
            "incomplete_lessons": list(base_profile.get("incomplete_lessons", [])),
            "topic_mastery": topic_mastery,
            "identified_misconceptions": misconceptions,
            "retention_estimates": {
                "predictions": retention["retention_predictions"].get("predictions", []),
                "high_risk_topics": high_risk,
                "revision_schedule": retention.get("revision_schedule", {}),
                "learning_priorities": retention.get("learning_priorities", {}),
            },
            "revision_history": valid_revisions,
            "exam_readiness": {
                "readiness_report": exam["readiness_report"],
                "coverage_report": exam["coverage_report"],
                "confidence_calibration": exam.get("confidence_calibration"),
            },
            "assessment_performance": {
                "quiz_attempt_count": len(valid_attempts),
                "mock_exam_count": len(mock_exam_history or []),
                "overall_consistency": base_profile.get("learning_consistency", "insufficient_data"),
            },
            "project_progress": {
                "completed_milestones": len(completed_projects),
                "active_milestones": active_projects,
            },
            "demonstrated_competencies": {
                "verified_proficient_count": passport.get("verified_proficient_competencies", 0),
                "total_competencies": passport.get("total_competencies", 0),
                "competency_profiles": passport.get("competency_profiles", []),
            },
            "preferences": prefs,
            "data_quality": {
                "evidence_timestamps": evidence_timestamps,
                "insufficient_evidence_topics": sorted(set(insufficient_evidence_topics)),
                "outdated_topics": sorted(set(outdated_topics)),
                "conflicts_resolved": progress_conflicts,
                "duplicate_records_removed": dup_attempts_removed + dup_revisions_removed,
                "has_sufficient_history": has_history,
            },
            "_engine_cache": {
                "retention": retention,
                "exam": exam,
                "passport": passport,
            },
        }
        if use_cache:
            self._state_cache[cache_key] = result
        return result
