"""Resource availability checker with technically justified alternatives."""

from __future__ import annotations

from typing import Any

_JUSTIFIED_ALTERNATIVES: dict[str, str] = {
    "switch": "Paperclip and two thumbtacks on cardboard (low-voltage <=9V DC only).",
    "breadboard": "Twisted insulated wire junctions taped on cardboard for 3V LED circuits.",
    "3v coin cell": "2x AA 1.5V battery pack in series (3V DC).",
}


def validate_project_resources(
    required_components: list[str],
    *,
    available_resources: list[str] | None = None,
    unavailable_resources: list[str] | None = None,
) -> dict[str, Any]:
    """Compare required components against student-declared resources."""
    reqs = [c.strip() for c in required_components if c and c.strip()]
    if available_resources is None and unavailable_resources is None:
        return {
            "resource_status": "unverified_resources",
            "available_components": [],
            "missing_components": [],
            "alternative_components": {},
            "required_components": reqs,
        }

    avail_set = {a.strip().lower() for a in (available_resources or []) if a and a.strip()}
    unavail_set = {u.strip().lower() for u in (unavailable_resources or []) if u and u.strip()}

    available: list[str] = []
    missing: list[str] = []
    alternatives: dict[str, str] = {}

    for comp in reqs:
        c_low = comp.lower()
        explicitly_unavail = any(u in c_low for u in unavail_set)
        explicitly_avail = (
            any(a in c_low or c_low in a for a in avail_set)
            if available_resources is not None
            else not explicitly_unavail
        )

        if explicitly_avail and not explicitly_unavail:
            available.append(comp)
        else:
            missing.append(comp)
            for key, alt in _JUSTIFIED_ALTERNATIVES.items():
                if key in c_low:
                    alternatives[comp] = alt
                    break

    if not missing:
        status = "all_available"
    elif len(alternatives) == len(missing):
        status = "alternatives_available"
    else:
        status = "missing_resources"

    return {
        "resource_status": status,
        "available_components": available,
        "missing_components": missing,
        "alternative_components": alternatives,
        "required_components": reqs,
    }
