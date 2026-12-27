"""End-to-end collaborative learning session orchestrator."""

from __future__ import annotations

from typing import Any

from ai.collaborative_learning.group_evaluator import evaluate_group_contributions
from ai.collaborative_learning.group_task_generator import generate_collaborative_task
from ai.collaborative_learning.peer_matching import form_balanced_learning_groups


class CollaborativeSessionManager:
    """Coordinates privacy-preserving group formation, tasks, and contribution evaluation."""

    def start_sessions(
        self,
        student_records: list[dict[str, Any]],
        *,
        target_topic: str,
        group_size: int = 2,
        language: str = "en",
    ) -> dict[str, Any]:
        """Form balanced groups and generate role-based tasks for each group."""
        matching = form_balanced_learning_groups(
            student_records,
            target_topic=target_topic,
            group_size=group_size,
        )
        if matching["status"] != "groups_formed":
            return {
                "ok": False,
                "status": matching["status"],
                "sessions": [],
                "reason": matching.get("reason"),
            }

        sessions = []
        for grp in matching["groups"]:
            task = generate_collaborative_task(
                topic=target_topic,
                members=grp["members"],
                language=language,
            )
            sessions.append({
                "group_id": grp["group_id"],
                "members": grp["members"],
                "complementary_competency_coverage": grp["complementary_competency_coverage"],
                "task": task,
                "private_profiles_exposed": False,
            })

        return {
            "ok": True,
            "status": "sessions_ready",
            "target_topic": target_topic,
            "session_count": len(sessions),
            "sessions": sessions,
            "gemini_called": False,
        }

    @staticmethod
    def complete_session(
        *,
        topic: str,
        expected_concepts: list[str],
        contributions: list[dict[str, str]],
    ) -> dict[str, Any]:
        """Evaluate peer contributions and return individual follow-ups + passport-ready evidence."""
        eval_res = evaluate_group_contributions(
            topic=topic,
            expected_concepts=expected_concepts,
            contributions=contributions,
        )
        passport_evidence = [
            {
                "student_id": item["student_id"],
                "teach_back_record": {
                    "status": "evaluated",
                    "topic": topic,
                    "concept_coverage": (item["marks_awarded"] or 0.0) / item["max_marks"],
                },
            }
            for item in eval_res.get("individual_evaluations", [])
        ]
        return {
            **eval_res,
            "passport_evidence_updates": passport_evidence,
        }
