"""Validated deterministic simulation models for Virtual Lab."""

from __future__ import annotations

from typing import Any

SIMULATION_SPECS: dict[str, dict[str, Any]] = {
    "ohms_law": {
        "title": "Ohm's Law (Low-Voltage DC Circuit)",
        "topic": "Electric Current",
        "params": {
            "voltage_v": {"min": 0.5, "max": 12.0, "unit": "V", "default": 6.0},
            "resistance_ohm": {"min": 1.0, "max": 1000.0, "unit": "ohm", "default": 10.0},
        },
        "output_units": {"current_a": "A", "power_w": "W"},
    },
    "series_parallel_circuits": {
        "title": "Series & Parallel Resistors",
        "topic": "Resistance",
        "params": {
            "voltage_v": {"min": 1.0, "max": 12.0, "unit": "V", "default": 6.0},
            "r1_ohm": {"min": 1.0, "max": 500.0, "unit": "ohm", "default": 10.0},
            "r2_ohm": {"min": 1.0, "max": 500.0, "unit": "ohm", "default": 10.0},
            "mode": {"allowed": ("series", "parallel"), "default": "series"},
        },
        "output_units": {"equivalent_resistance_ohm": "ohm", "total_current_a": "A"},
    },
    "speed_distance_time": {
        "title": "Speed, Distance & Time",
        "topic": "Motion",
        "params": {
            "distance_m": {"min": 1.0, "max": 10000.0, "unit": "m", "default": 100.0},
            "time_s": {"min": 0.5, "max": 3600.0, "unit": "s", "default": 10.0},
        },
        "output_units": {"speed_mps": "m/s"},
    },
    "force_motion": {
        "title": "Force, Mass & Acceleration",
        "topic": "Force and Pressure",
        "params": {
            "force_n": {"min": 0.1, "max": 500.0, "unit": "N", "default": 20.0},
            "mass_kg": {"min": 0.1, "max": 200.0, "unit": "kg", "default": 4.0},
        },
        "output_units": {"acceleration_mps2": "m/s^2"},
    },
    "density_volume": {
        "title": "Density, Mass & Volume",
        "topic": "Density",
        "params": {
            "mass_g": {"min": 1.0, "max": 5000.0, "unit": "g", "default": 200.0},
            "volume_cm3": {"min": 1.0, "max": 5000.0, "unit": "cm^3", "default": 100.0},
        },
        "output_units": {"density_g_cm3": "g/cm^3"},
    },
    "linear_function": {
        "title": "Linear Function y = mx + c",
        "topic": "Linear Equations",
        "params": {
            "m": {"min": -20.0, "max": 20.0, "unit": "slope", "default": 2.0},
            "x": {"min": -100.0, "max": 100.0, "unit": "x", "default": 3.0},
            "c": {"min": -100.0, "max": 100.0, "unit": "intercept", "default": 1.0},
        },
        "output_units": {"y": "value"},
    },
}


def validate_simulation_params(experiment_id: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    """Validate simulation parameters against safe bounds and allowed values."""
    spec = SIMULATION_SPECS.get(experiment_id)
    if spec is None:
        return {"ok": False, "error": f"Unknown experiment_id '{experiment_id}'."}

    raw = params or {}
    clean: dict[str, Any] = {}
    for pname, rule in spec["params"].items():
        val = raw.get(pname, rule["default"])
        if "allowed" in rule:
            sval = str(val).strip().lower()
            if sval not in rule["allowed"]:
                return {"ok": False, "error": f"Parameter '{pname}' must be one of {rule['allowed']}."}
            clean[pname] = sval
        else:
            try:
                fval = float(val)
            except (TypeError, ValueError):
                return {"ok": False, "error": f"Parameter '{pname}' must be numeric."}
            if fval < rule["min"] or fval > rule["max"]:
                return {
                    "ok": False,
                    "error": f"Parameter '{pname}'={fval} outside safe educational range [{rule['min']}, {rule['max']}] {rule['unit']}.",
                }
            clean[pname] = fval

    return {"ok": True, "params": clean, "spec": spec}
