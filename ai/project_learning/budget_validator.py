"""Budget validator using only verified caller-supplied component prices."""

from __future__ import annotations

from typing import Any


def validate_project_budget(
    required_components: list[str],
    *,
    student_budget: float | None = None,
    verified_pricing: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Validate project cost against student_budget without inventing market prices."""
    if not verified_pricing:
        return {
            "budget_status": "unverified_pricing",
            "estimated_cost": None,
            "student_budget": student_budget,
            "overrun_amount": None,
            "note": "Component prices are unverified; provide local prices to check budget.",
        }

    missing_prices = [c for c in required_components if c not in verified_pricing]
    total_cost = 0.0
    for c in required_components:
        if c not in verified_pricing:
            continue
        try:
            price = float(verified_pricing[c])
        except (TypeError, ValueError):
            missing_prices.append(c)
            continue
        if price < 0:
            return {
                "budget_status": "invalid_pricing",
                "estimated_cost": None,
                "student_budget": student_budget,
                "note": f"Negative price is invalid for component '{c}'.",
            }
        total_cost += price
    total_cost = round(total_cost, 2)

    if missing_prices:
        return {
            "budget_status": "partial_unverified_pricing",
            "estimated_cost": total_cost,
            "student_budget": student_budget,
            "missing_price_components": missing_prices,
            "overrun_amount": (
                round(max(0.0, total_cost - student_budget), 2)
                if student_budget is not None
                else None
            ),
            "note": f"Prices missing for: {', '.join(missing_prices)}.",
        }

    if student_budget is None:
        return {
            "budget_status": "verified_no_limit",
            "estimated_cost": total_cost,
            "student_budget": None,
            "overrun_amount": None,
            "note": "Calculated from verified component prices.",
        }

    overrun = round(total_cost - float(student_budget), 2)
    return {
        "budget_status": "within_budget" if overrun <= 0 else "over_budget",
        "estimated_cost": total_cost,
        "student_budget": float(student_budget),
        "overrun_amount": max(0.0, overrun),
        "note": (
            "Project fits within student budget."
            if overrun <= 0
            else f"Exceeds budget by {overrun}; consider lower-cost alternatives."
        ),
    }
