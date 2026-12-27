# VidyaSetu Cognitive AI Engine — Reproducible Electricity Demo (`cognitive_engine_demo.md`)

**Synthetic Test Student:** `synthetic-student-round5` *(clearly marked test data; Gemini response mocked)*  
**Reproducible Command:** `python -m unittest tests.test_round5_cognitive_engine -v`

## Observed Execution Output

1. **Concept Graph Prerequisites:** `Electric Charge -> Electric Current -> Voltage -> Resistance` (cycle prevention verified).
2. **Learning Gap Prediction (`Electric Current`):**
   - `risk_level`: `"medium"` (`risk_score: 0.35`, `confidence: "moderate"`)
   - `weak_prerequisites`: `["Electric Charge"]`
   - `supporting_evidence`: `["Prerequisite 'Electric Charge' needs revision (30.0%)."]`
3. **Teaching Strategy Selected:** `SIMPLE_EXPLANATION` — *"Prerequisite learning gap detected; starting with a simple explanation."*
4. **Explainable Recommendation:**
   - `recommended_topic`: `"Electric Charge"` (`related_lesson: "PHY_ELEC"`, `priority: "high"`)
   - `reason`: `"Direct quiz accuracy is 30.0% across 2 attempts."`
   - `recommended_action`: `"Review Electric Charge using revision mode and complete a short practice quiz."`
5. **Telugu Explanation & Grounding:** Delivered Telugu response (`విద్యుత్ ప్రవాహం అంటే ఆవేశాల ప్రవాహం.`) with grounding attribution attached.
6. **Pre/Post Reassessment (`1/5` -> `5/5`):** `observed_delta_percent: 80.0`, `intervention_outcome: "positive_change_observed"`, and `updated_knowledge_state` refreshed.
7. **Synthetic Benchmark (`evaluate_gap_predictor`):** On 4 synthetic profiles (`synthetic_test_data_only`), baseline `f1_score: 0.0` vs. graph-aware `f1_score: 1.0` *(real-world predictive performance not yet established)*.
