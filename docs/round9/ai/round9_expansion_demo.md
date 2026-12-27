# Round 9 Expansion Demo (Electricity Collaboration, Debate & Cohort Patterns)

1. **Balanced Peer Group:** `form_balanced_learning_groups()` pairs `s1` (`conceptual_understanding` proficient) and `s2` (`practical_application` proficient) with `private_profiles_exposed=False`.
2. **Group Evaluation:** `evaluate_group_contributions()` scores `s1` and `s2` individually and reaches `group_understanding_percent=100.0`.
3. **Socratic Debate:** `evaluate_student_argument()` scores a balanced parallel-circuit argument at `5.0/5.0` (`opinion_neutral_scoring=True`) while flagging unsupported numeric claims (`999 volts`).
4. **Cohort Pattern Discovery:** `discover_cohort_learning_patterns()` blocks cohorts `< 5` (`insufficient_cohort_size_privacy_guard`) and flags `Voltage` (`current_vs_voltage`) on a 6-student cohort (`individual_records_exposed=False`, `observational_correlation_only=True`).
