# Round 6 AI Demo Script — Electricity Longitudinal Retention Scenario

**Engine:** `RetentionIntelligenceEngine` (`ai/retention_engine/engine.py`)  
**Mode:** Offline-First (`offline_mode=True`, `gemini_called=False`, `source="local_retention_engine"`)

## Scenario Walkthrough

1. **Student History Input (Class 8 Physics — Electricity):**
   - `Electric Charge`: 90% (14 days ago), 90% (4 days ago), 1 passed revision (6 days ago).
   - `Electric Current`: 80% (12 days ago), dropped to 50% (1 day ago, tagged misconception `current_vs_voltage`).
   - `Voltage`: 70% (3 days ago), 80% (1 day ago), no revision yet.
   - `Magnetism`: incomplete lesson (`PHY_MAG`).

2. **Observed Engine Output:**
   - **Longitudinal States:** `{"newly_learned": 1, "currently_understood": 1, "retention_decline": 1, "requires_reassessment": 0, "insufficient_evidence": 2}`
   - **Retention Predictions:**
     - `Electric Charge`: `retention_probability=0.728`, `forgetting_risk=0.272`, `risk_band="low"`, `confidence="moderate"`
     - `Electric Current`: `retention_probability=0.7788`, `forgetting_risk=0.2212`, `risk_band="low"`, `confidence="moderate"`
     - `Voltage`: `retention_probability=0.8338`, `forgetting_risk=0.1662`, `risk_band="low"`, `confidence="moderate"`
     - `Electricity` / `Magnetism` (no quiz attempts): `risk_band="uncertain"`, `confidence="low"` (cold-start guard)
   - **Top Priority Action:** `Electric Current` (`action_type="spaced_revision"`, `urgency_score=92`, `priority="high"`, `due_date="2026-12-28"`)
   - **Selected Revision Strategy:** `MISCONCEPTION_CORRECTION` (Telugu `preferred_language="te"` supported offline)
   - **Active Recall Check:** Returns sanitized assessment-mode Electricity questions (answers hidden pre-submission).
   - **Post-Revision Delayed Reassessment (`evaluate_long_term_retention`):**
     - Initial: `5/10` (50%) → Immediate Reassessment: `9/10` (90%) → Delayed Reassessment (+14 days): `8/10` (80%)
     - Observed Outcome: `retention_outcome="sustained_mastery"`, `retention_gain_percent=30.0`, `post_revision_decay_percent=10.0`.
