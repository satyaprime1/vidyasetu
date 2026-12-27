"""Longitudinal Skill Passport comparison and bilingual summary formatter."""

from __future__ import annotations

from typing import Any

_LEVEL_ORDER = {
    "insufficient_evidence": 0,
    "emerging": 1,
    "developing": 2,
    "proficient": 3,
    "exemplary": 4,
}


def compare_skill_passports(
    previous_passport: dict[str, Any],
    current_passport: dict[str, Any],
) -> dict[str, Any]:
    """Compare two Student Skill Passports over time to identify growth and regressions."""
    prev_map = {
        p["competency_id"]: p
        for p in previous_passport.get("competency_profiles", [])
    }
    curr_map = {
        p["competency_id"]: p
        for p in current_passport.get("competency_profiles", [])
    }

    improved: list[dict[str, Any]] = []
    declined: list[dict[str, Any]] = []
    unchanged: list[str] = []

    for comp_id, curr in curr_map.items():
        prev = prev_map.get(comp_id)
        if prev is None:
            continue
        p_rank = _LEVEL_ORDER.get(prev.get("proficiency", "insufficient_evidence"), 0)
        c_rank = _LEVEL_ORDER.get(curr.get("proficiency", "insufficient_evidence"), 0)
        if c_rank > p_rank:
            improved.append({
                "competency_id": comp_id,
                "name": curr["name"],
                "from_level": prev["proficiency"],
                "to_level": curr["proficiency"],
            })
        elif c_rank < p_rank:
            declined.append({
                "competency_id": comp_id,
                "name": curr["name"],
                "from_level": prev["proficiency"],
                "to_level": curr["proficiency"],
            })
        else:
            unchanged.append(comp_id)

    prev_ev = int((previous_passport.get("evidence_summary") or {}).get("total_validated_records") or 0)
    curr_ev = int((current_passport.get("evidence_summary") or {}).get("total_validated_records") or 0)

    return {
        "student_id": current_passport.get("student_id"),
        "evidence_delta": curr_ev - prev_ev,
        "improved_competencies": improved,
        "declined_competencies": declined,
        "unchanged_competencies": unchanged,
        "proficient_delta": (
            int(current_passport.get("verified_proficient_competencies") or 0)
            - int(previous_passport.get("verified_proficient_competencies") or 0)
        ),
    }


def format_passport_summary(
    passport: dict[str, Any],
    *,
    language: str = "en",
) -> str:
    """Format an explainable Telugu or English summary of a Student Skill Passport."""
    strengths = passport.get("demonstrated_strengths") or []
    gaps = [g["competency_name"] for g in (passport.get("skill_gaps") or [])]
    ev_count = (passport.get("evidence_summary") or {}).get("total_validated_records", 0)

    if language.lower() == "te":
        s_txt = ", ".join(strengths) if strengths else "ఇంకా నిర్ధారించబడలేదు"
        g_txt = ", ".join(gaps) if gaps else "లేవు"
        return (
            f"విద్యార్థి నైపుణ్య పాస్‌పోర్ట్ ({ev_count} ధృవీకరించబడిన ఆధారాలు): "
            f"బలాలు: {s_txt}. మెరుగుపరచవలసిన నైపుణ్యాలు: {g_txt}."
        )

    s_txt = ", ".join(strengths) if strengths else "None verified yet"
    g_txt = ", ".join(gaps) if gaps else "None identified"
    return (
        f"Student Skill Passport ({ev_count} verified evidence records): "
        f"Strengths: {s_txt}. Areas to develop: {g_txt}."
    )
