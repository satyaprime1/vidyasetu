"""Deterministic AI Interactive Virtual Lab Engine."""

from __future__ import annotations

from typing import Any

from ai.experiential_learning.simulation_registry import validate_simulation_params


def run_simulation(
    experiment_id: str,
    params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Execute a deterministic scientific/mathematical simulation."""
    check = validate_simulation_params(experiment_id, params)
    if not check["ok"]:
        return {"ok": False, "experiment_id": experiment_id, "error": check["error"]}

    p = check["params"]
    spec = check["spec"]
    series_data: list[dict[str, float]] = []

    if experiment_id == "ohms_law":
        v, r = p["voltage_v"], p["resistance_ohm"]
        i = round(v / r, 4)
        pw = round(v * i, 4)
        outputs = {"current_a": i, "power_w": pw}
        explanation = f"By Ohm's Law (I = V / R), {v} V across {r} ohm produces {i} A."
        series_data = [{"resistance_ohm": float(rk), "current_a": round(v / rk, 4)} for rk in (max(1.0, r * 0.5), r, min(1000.0, r * 2.0))]
    elif experiment_id == "series_parallel_circuits":
        v, r1, r2, mode = p["voltage_v"], p["r1_ohm"], p["r2_ohm"], p["mode"]
        req = round(r1 + r2, 3) if mode == "series" else round((r1 * r2) / (r1 + r2), 3)
        if req <= 0:
            return {"ok": False, "experiment_id": experiment_id, "error": "Equivalent resistance must be positive."}
        i = round(v / req, 4)
        outputs = {"equivalent_resistance_ohm": req, "total_current_a": i}
        explanation = f"In {mode} connection, equivalent resistance is {req} ohm, giving {i} A at {v} V."
    elif experiment_id == "speed_distance_time":
        d, t = p["distance_m"], p["time_s"]
        s = round(d / t, 3)
        outputs = {"speed_mps": s}
        explanation = f"Speed = Distance / Time = {d} m / {t} s = {s} m/s."
    elif experiment_id == "force_motion":
        f, m = p["force_n"], p["mass_kg"]
        a = round(f / m, 3)
        outputs = {"acceleration_mps2": a}
        explanation = f"By Newton's Second Law (a = F / m), {f} N on {m} kg gives {a} m/s^2."
    elif experiment_id == "density_volume":
        m, vol = p["mass_g"], p["volume_cm3"]
        dens = round(m / vol, 3)
        outputs = {"density_g_cm3": dens}
        explanation = f"Density = Mass / Volume = {m} g / {vol} cm^3 = {dens} g/cm^3."
    else:  # linear_function
        m, x, c = p["m"], p["x"], p["c"]
        y = round(m * x + c, 3)
        outputs = {"y": y}
        explanation = f"For y = {m}({x}) + {c}, y = {y}."

    return {
        "ok": True,
        "experiment_id": experiment_id,
        "title": spec["title"],
        "topic": spec["topic"],
        "inputs": p,
        "outputs": outputs,
        "output_units": spec["output_units"],
        "series_data": series_data,
        "explanation": explanation,
        "offline_supported": True,
        "gemini_called": False,
        "disclaimer": "Simplified low-voltage educational simulation; real-world components have tolerance and internal resistance.",
    }
