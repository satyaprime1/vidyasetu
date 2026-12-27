"""Phase 6 — Assessment and Learning Outcome Alignment Engine."""

from __future__ import annotations

from typing import Any

from ai.exam_intelligence.exam_question_selector import _infer_cognitive_category

BLOOM_LEVELS: tuple[str, ...] = (
    "Remembering",
    "Understanding",
    "Applying",
    "Analysing",
    "Evaluating",
    "Creating",
)

_BLOOM_RANK: dict[str, int] = {lvl: idx for idx, lvl in enumerate(BLOOM_LEVELS)}


def _map_to_bloom(question_text: str, difficulty: str) -> str:
    lower = question_text.lower()
    if any(k in lower for k in ("design", "construct", "propose", "create")):
        return "Creating"
    if any(k in lower for k in ("evaluate", "justify", "critique", "compare")):
        return "Evaluating"
    cat = _infer_cognitive_category(question_text, difficulty)
    if cat == "Problem-solving":
        return "Applying"
    if cat in BLOOM_LEVELS:
        return cat
    return "Understanding"


def analyze_assessment_alignment(
    *,
    learning_outcomes: list[dict[str, Any]],
    outcome_mappings: list[dict[str, Any]],
    questions: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Verify whether assessment questions measure the cognitive level expected by outcomes."""
    q_by_id = {str(q.get("id") or ""): q for q in (questions or []) if isinstance(q, dict)}
    map_by_id = {m["outcome_id"]: m for m in outcome_mappings}

    outcome_alignments: list[dict[str, Any]] = []
    memorisation_only_alerts: list[dict[str, Any]] = []

    for lo in learning_outcomes:
        lo_id = str(lo.get("outcome_id") or "")
        expected_cog = str(lo.get("expected_cognitive_level") or "Understanding")
        expected_rank = _BLOOM_RANK.get(expected_cog, 1)
        mapping = map_by_id.get(lo_id, {})
        mapped_qs = mapping.get("questions", [])

        q_details: list[dict[str, Any]] = []
        max_tested_rank = -1
        total_marks = 0

        for mq in mapped_qs:
            qid = str(mq.get("resource_id") or "")
            full_q = q_by_id.get(qid, {})
            q_text = str(full_q.get("question") or mq.get("title") or "")
            diff = str(full_q.get("difficulty") or "medium").lower()
            marks = int(full_q.get("marks") or 1)
            total_marks += marks
            bloom = _map_to_bloom(q_text, diff)
            rank = _BLOOM_RANK.get(bloom, 1)
            if rank > max_tested_rank:
                max_tested_rank = rank
            q_details.append(
                {
                    "question_id": qid,
                    "cognitive_level": bloom,
                    "difficulty": diff,
                    "marks": marks,
                }
            )

        if not q_details:
            status = "UNASSESSED"
            proposal = f"Add at least one '{expected_cog}'-level question for '{lo_id}'."
        elif expected_rank >= 2 and max_tested_rank <= 1:
            status = "MEMORISATION_ONLY_GAP"
            proposal = (
                f"Outcome '{lo_id}' expects '{expected_cog}' (application/higher-order), "
                "but linked questions only test Remembering/Understanding. Add numerical or scenario-based questions."
            )
            memorisation_only_alerts.append({"outcome_id": lo_id, "expected": expected_cog, "proposal": proposal})
        else:
            status = "ALIGNED"
            proposal = None

        outcome_alignments.append(
            {
                "outcome_id": lo_id,
                "expected_cognitive_level": expected_cog,
                "alignment_status": status,
                "question_count": len(q_details),
                "total_marks": total_marks,
                "questions": q_details,
                "proposed_improvement": proposal,
            }
        )

    return {
        "outcome_alignments": outcome_alignments,
        "memorisation_only_alerts": memorisation_only_alerts,
        "blueprint_fabricated": False,
    }
