# Virtual Lab & Simulation Models (`ai/experiential_learning/`)

- `simulation_registry.py`: Validates parameter bounds and physical units for `ohms_law` (`0.5–12.0 V`, `1–1000 ohm`), `series_parallel_circuits`, `speed_distance_time`, `force_motion`, `density_volume`, and `linear_function`.
- `virtual_lab_engine.py`: Deterministic calculations (`I = V / R`, `a = F / m`, `d = m / V`, `y = mx + c`) with `series_data`, scientific explanations, and low-voltage educational disclaimers (`gemini_called=False`).
- `what_if_generator.py`: Prediction-first scenarios (`generate_what_if_challenge`, `evaluate_what_if_prediction`) comparing student predictions against deterministic simulation outputs.
