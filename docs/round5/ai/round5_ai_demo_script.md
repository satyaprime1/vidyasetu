# VidyaSetu Round 5 Judge-Ready Demo Script (`round5_ai_demo_script.md`)

**Synthetic Test Student:** `synthetic-student-round5` *(clearly marked test data)*  
**Target Lesson:** `PHY001` — *Force, Friction and Pressure* (`data/class8_sample_lessons.json`)  
**Reproducible Automated Execution:** `python -m unittest tests.test_round5_intelligence_engine -v`

## 11-Step Demonstration Sequence
1. **Select Lesson:** `PHY001` (*Force, Friction and Pressure*).
2. **Initial Diagnostic:** `engine.run_diagnostic(phy_lesson, limit=1)` returns `phy-q1` with `correct_answer` hidden (`assessment_mode=True`).
3. **Incorrect Attempt:** Student answers `"150 Pa"` with reasoning `"pressure = force * area"`.
4. **Misconception Identified:** `detect_misconceptions()` flags `MISC-PRESSURE-MULT` (`confirmed_pattern`: multiplying Force × Area instead of dividing Force / Area).
5. **Telugu Corrective Explanation:** `engine.teach_concept(..., language="te")` returns Telugu corrective explanation (`సవరణ వివరణ`) + Telugu guided explanation.
6. **Follow-Up Verification:** Guided response includes `verification_question` in Telugu.
7. **Targeted Practice:** `engine.generate_targeted_practice(...)` selects matching practice question with `recommendation_reason`.
8. **Practice Completion & 9. Reassessment:** Student completes practice and scores `2/2` (`100%`) on reassessment.
10. **Pre/Post Comparison:** `measure_learning_improvement()` reports `0% -> 100.0%` (`observed_delta_percent: +100.0`, `Needs Reassessment/Emerging -> Mastered`) and `verify_misconception_corrected()` returns `status: "corrected"`.
11. **Next Learning Recommendation:** `generate_learning_path()` returns `ready_for_harder_concept: True` and next uncompleted Class 8 lessons.
