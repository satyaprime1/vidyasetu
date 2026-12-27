"""Post-project improvement intelligence suggesting realistic next challenges."""

from __future__ import annotations

from typing import Any

_NEXT_CHALLENGES: dict[str, dict[str, Any]] = {
    "proj_elec_led_circuit": {
        "suggested_improvements": [
            "Add a second LED in parallel to compare brightness with a series circuit.",
            "Replace the paperclip switch with a cardboard sliding dimmer using pencil graphite.",
        ],
        "additional_concepts": ["Resistance", "Parallel vs. Series Circuits"],
        "next_project_id": "proj_elec_conductivity_tester",
        "next_challenge": "Build the Basic Electrical Conductivity Demonstration using your existing 3V battery and LED.",
    },
    "proj_elec_conductivity_tester": {
        "suggested_improvements": [
            "Test salt water vs. distilled water safely using 3V DC only.",
            "Rank materials from brightest LED (lowest resistance) to dimmest.",
        ],
        "additional_concepts": ["Resistance", "Voltage"],
        "next_project_id": "proj_elec_night_light",
        "next_challenge": "Progress to the Automatic Night-Light Model (LDR) when a breadboard and LDR are available.",
    },
}


def suggest_project_improvements(
    *,
    project_id: str,
    observed_results: str | None = None,
    unavailable_resources: list[str] | None = None,
) -> dict[str, Any]:
    """Suggest realistic improvements and next challenges without inventing results."""
    if not observed_results or not observed_results.strip():
        return {
            "status": "insufficient_evidence",
            "suggested_improvements": [],
            "message": "Share your observed testing results before requesting improvement suggestions.",
        }

    template = _NEXT_CHALLENGES.get(project_id)
    if template is None:
        return {
            "status": "evaluated",
            "project_id": project_id,
            "suggested_improvements": [
                "Repeat 3 measurement trials and record any variations in a notebook table.",
            ],
            "additional_concepts": ["Experimental Reliability"],
            "next_project_id": None,
            "next_challenge": "Document your observations and share them with your teacher.",
        }

    unavail = {r.strip().lower() for r in (unavailable_resources or []) if r}
    next_challenge = template["next_challenge"]
    if "ldr" in unavail and template.get("next_project_id") == "proj_elec_night_light":
        next_challenge = "Try comparing series vs. parallel LED circuits using your existing 3V battery."

    return {
        "status": "evaluated",
        "project_id": project_id,
        "observed_results_summary": observed_results.strip(),
        "suggested_improvements": template["suggested_improvements"],
        "additional_concepts": template["additional_concepts"],
        "next_project_id": template["next_project_id"],
        "next_challenge": next_challenge,
    }
