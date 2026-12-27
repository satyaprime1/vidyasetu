# Round 8 Experiential Learning Demo (Class 8 Electricity)

1. **Multimodal Lesson & Telugu Terms:** `AdaptiveMultimodalStudio.build_learning_package()` transforms `PHY_ELEC` into bilingual Telugu/English explanations (`gemini_called=False`).
2. **Ohm's Law Virtual Lab & What-If:** `run_simulation("ohms_law", {"voltage_v": 6.0, "resistance_ohm": 20.0})` outputs `current_a=0.3` A; `evaluate_what_if_prediction()` confirms `"decreases by half"` matches `0.6 A -> 0.3 A`.
3. **Teach-Back & Oral Viva:** `evaluate_teach_back()` identifies missing `voltage` concept (`understanding_level="partial"`); `conduct_oral_viva_turn()` evaluates transcribed response and asks a follow-up on `ampere`.
4. **Multimodal Consistency Audit:** `audit_multimodal_package_consistency()` returns `consistent=True` anchored to the original lesson text.
