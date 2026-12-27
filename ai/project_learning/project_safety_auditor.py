"""Deterministic educational project safety auditor."""

from __future__ import annotations

from typing import Any

from ai.project_learning.concept_project_mapper import validate_project_safety

_CHEMICAL_HAZARDS = ("acid", "bleach", "ammonia", "mercury", "solvent", "explosive")
_THERMAL_SHARP_HAZARDS = ("soldering iron", "open flame", "candle", "razor", "sharp knife", "stove")
_UNCERTAIN_PATTERNS = ("unknown chemical", "unlabelled", "unspecified voltage", "mystery liquid")


def audit_project_safety(project: dict[str, Any]) -> dict[str, Any]:
    """Audit components and steps for electrical, chemical, thermal, and uncertain hazards."""
    base_check = validate_project_safety(project)
    text = " ".join([
        str(project.get("title") or project.get("project_title") or ""),
        str(project.get("objective") or project.get("problem_statement") or ""),
        " ".join(str(c) for c in project.get("required_components", [])),
        " ".join(str(s) for s in project.get("implementation_steps", [])),
    ]).lower()

    hazards: list[dict[str, str]] = []
    if not base_check["safe"]:
        hazards.append({
            "identified_hazard": ", ".join(base_check["flagged_hazards"]),
            "risk_classification": "critical_electrical",
            "reason": base_check["reason"],
            "safe_alternative": "Use a 1.5V–9V DC battery cell with a current-limiting resistor.",
            "required_supervision": "Rejected — mains/high-voltage experiments are forbidden.",
        })

    chem_hits = [h for h in _CHEMICAL_HAZARDS if h in text]
    if chem_hits:
        hazards.append({
            "identified_hazard": ", ".join(chem_hits),
            "risk_classification": "chemical_hazard",
            "reason": f"Hazardous chemical(s) referenced: {', '.join(chem_hits)}.",
            "safe_alternative": "Use safe household indicators like turmeric or red cabbage water.",
            "required_supervision": "Rejected without lab supervision.",
        })

    uncertain_hits = [u for u in _UNCERTAIN_PATTERNS if u in text]
    if uncertain_hits:
        hazards.append({
            "identified_hazard": ", ".join(uncertain_hits),
            "risk_classification": "uncertain_safety",
            "reason": f"Unspecified/ambiguous material or voltage: {', '.join(uncertain_hits)}.",
            "safe_alternative": "Specify exact low-voltage battery rating and safe materials.",
            "required_supervision": "Teacher review required before approval.",
        })

    sharp_hits = [t for t in _THERMAL_SHARP_HAZARDS if t in text]
    if sharp_hits:
        hazards.append({
            "identified_hazard": ", ".join(sharp_hits),
            "risk_classification": "moderate_physical",
            "reason": f"Requires careful tool handling: {', '.join(sharp_hits)}.",
            "safe_alternative": "Use pre-stripped wires, tape, or safety scissors.",
            "required_supervision": "Adult supervision required.",
        })

    if any(h["risk_classification"] in ("critical_electrical", "chemical_hazard") for h in hazards):
        safety_status = "unsafe_rejected"
        supervision = "Not permitted for student self-study; unsafe hazard detected."
    elif any(h["risk_classification"] == "uncertain_safety" for h in hazards):
        safety_status = "uncertain_review_required"
        supervision = "Human/teacher safety review required; uncertain safety is not approved."
    elif hazards:
        safety_status = "safe_with_supervision"
        supervision = "Adult supervision required for tool handling."
    else:
        safety_status = "safe"
        supervision = "Standard classroom/home adult awareness."

    return {
        "safety_status": safety_status,
        "hazards": hazards,
        "safe_alternatives": [h["safe_alternative"] for h in hazards],
        "supervision_requirements": supervision,
    }
