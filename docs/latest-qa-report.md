# VidyaSetu – Latest Automated QA Report

- **Generated (UTC):** `2026-12-27T13:23:45Z`
- **Runner:** `scripts/run_qa_checks.py`
- **Overall Result:** `PASS` (13/13 checks passed)

## 1. Checks Executed

| Check Name | Status | Exit Code | Duration (s) | Details |
| :--- | :--- | :--- | :--- | :--- |
| Validator: audit_a11y_and_performance.py | PASS | 0 | 0.123 | [PASS] A11y & Perf audit: 13 HTML files, 14 JSON files | core=156.32 KB raw / 29.54 KB gz (2G=4.84s, 3G=0.60s). |
| Validator: audit_ai_eval_bank.py | PASS | 0 | 0.046 | [PASS] AI eval bank audit: 30 scenarios (en=17, te=13, grounded=20, fallback=5, edge=5). |
| Validator: audit_content_quality.py | PASS | 0 | 0.046 | [PASS] Content quality audit: 54 MCQs, 0 dup options, balance max=29.6%, avg TE ratio=0.970. |
| Validator: audit_offline_readiness.py | PASS | 0 | 0.049 | [PASS] Offline readiness audit: 14 files, core=160,069 bytes (156.32 KB / 500 KB budget). |
| Validator: audit_pwa_readiness.py | PASS | 0 | 0.042 | [PASS] PWA readiness audit (fixture_dry_run): Live frontend PWA files: Pending Frontend Merge (dry-run fixture checks executed). |
| Validator: validate_e2e_integration.py | PASS | 0 | 0.052 | [PASS] R6 E2E integration: 5 scenarios, 4 lesson refs, 10 quiz refs, 1 dup check, 2 TE checks. |
| Validator: validate_lessons.py | PASS | 0 | 0.044 | [PASS] Validated lessons.json (10 lessons, 127316 bytes). |
| Validator: validate_progress_state.py | PASS | 0 | 0.042 | [PASS] Progress state validation: 7 scenarios, 7 lesson refs, 3 quiz refs, 2 duplicate event_ids caught, 2 Telugu notes verified. |
| Validator: validate_quizzes.py | PASS | 0 | 0.078 | [PASS] Validated quizzes.json (24 questions, 31239 bytes). |
| Validator: verify_r7_conflict_sync.py | PASS | 0 | 0.092 | [PASS] R7 conflict-safe sync: 10/10 checks passed | convergence=100/100 | live=Pending Backend URL. |
| Validator: verify_r8_live_integration.py | PASS | 0 | 1.777 | [PASS] R8 HTTP integration (loopback): 15/15 passed | p50=0.68 ms | p95=16.35 ms | burst=1/16 | tenant=PASS | tamper=PASS | etag=PASS | restart=PASS. |
| Validator: verify_r9_ai_and_insights.py | PASS | 0 | 0.096 | [PASS] R9 AI & Insights QA: grounding=24/24 | pairs=12/PASS | safety=16/16 | uncertainty=8/8 | cohorts=10/10 | secrets=0 | NFC=PASS | live=Pending Live Endpoint. |
| Unit Tests: tests/ | PASS | 0 | 17.281 | Ran 138 tests in 17.058s |

## 2. Low-Bandwidth Payload Audit (`sample_data/*.json`)

| File | Size (Bytes) | Size (KB) | Notes |
| :--- | :--- | :--- | :--- |
| `sample_data/ai_fallback_eval_bank.json` | 25,691 | 25.09 KB | JSON payload |
| `sample_data/api_contract_expectations.json` | 4,467 | 4.36 KB | JSON payload |
| `sample_data/e2e_integration_scenarios.json` | 5,218 | 5.10 KB | JSON payload |
| `sample_data/lessons.json` | 128,830 | 125.81 KB | 10 lessons |
| `sample_data/offline_cache_scenarios.json` | 2,426 | 2.37 KB | JSON payload |
| `sample_data/progress_persistence_scenarios.json` | 5,991 | 5.85 KB | JSON payload |
| `sample_data/pwa_audit_fixtures.json` | 1,608 | 1.57 KB | JSON payload |
| `sample_data/qa_sync_fixtures.json` | 4,575 | 4.47 KB | QA sync fixtures |
| `sample_data/quizzes.json` | 31,239 | 30.51 KB | 24 questions |
| `sample_data/r11_judge_qa_and_rehearsal.json` | 23,533 | 22.98 KB | JSON payload |
| `sample_data/r7_sync_edge_cases.json` | 12,509 | 12.22 KB | JSON payload |
| `sample_data/r8_live_integration_matrix.json` | 15,269 | 14.91 KB | JSON payload |
| `sample_data/r9_ai_safety_and_insights.json` | 27,932 | 27.28 KB | JSON payload |
| `sample_data/sync_stress_scenarios.json` | 17,317 | 16.91 KB | JSON payload |
| **Total** | **306,605** | **299.42 KB** | Offline-ready UTF-8 JSON |

## 3. Raw Check Outputs

### Validator: audit_a11y_and_performance.py
```text
[PASS] A11y & Perf audit: 13 HTML files, 14 JSON files | core=156.32 KB raw / 29.54 KB gz (2G=4.84s, 3G=0.60s).
JSON: docs\a11y-performance-metrics.json | MD: docs\a11y-performance-report.md
```

### Validator: audit_ai_eval_bank.py
```text
[PASS] AI eval bank audit: 30 scenarios (en=17, te=13, grounded=20, fallback=5, edge=5).
Metrics saved to: docs\ai-eval-metrics.json
```

### Validator: audit_content_quality.py
```text
[PASS] Content quality audit: 54 MCQs, 0 dup options, balance max=29.6%, avg TE ratio=0.970.
Readability (avg words/sentence): EN=17.87, TE=13.08 | Answer distribution: {'0': 14, '1': 16, '2': 16, '3': 8}
Metrics saved to: docs\content-quality-metrics.json
```

### Validator: audit_offline_readiness.py
```text
[PASS] Offline readiness audit: 14 files, core=160,069 bytes (156.32 KB / 500 KB budget).
--------------------------------------------------------------------------
File                                        Bytes         KB   URLs   Status
--------------------------------------------------------------------------
sample_data/ai_fallback_eval_bank.json     25,691      25.09      0     PASS
sample_data/api_contract_expectations.json      4,467       4.36      0     PASS
sample_data/e2e_integration_scenarios.json      5,218       5.10      0     PASS
sample_data/lessons.json                  128,830     125.81      0     PASS
sample_data/offline_cache_scenarios.json      2,426       2.37      0     PASS
sample_data/progress_persistence_scenarios.json      5,991       5.85      0     PASS
sample_data/pwa_audit_fixtures.json         1,608       1.57      1     PASS
sample_data/qa_sync_fixtures.json           4,575       4.47      0     PASS
sample_data/quizzes.json                   31,239      30.51      0     PASS
sample_data/r11_judge_qa_and_rehearsal.json     23,533      22.98      0     PASS
sample_data/r7_sync_edge_cases.json        12,509      12.22      0     PASS
sample_data/r8_live_integration_matrix.json     15,269      14.91      0     PASS
sample_data/r9_ai_safety_and_insights.json     27,932      27.28      0     PASS
sample_data/sync_stress_scenarios.json     17,317      16.91      0     PASS
--------------------------------------------------------------------------
Total sample_data/ footprint: 306,605 bytes (299.42 KB)
Metrics saved to: docs\offline-readiness-metrics.json
```

### Validator: audit_pwa_readiness.py
```text
[PASS] PWA readiness audit (fixture_dry_run): Live frontend PWA files: Pending Frontend Merge (dry-run fixture checks executed).
JSON: docs\pwa-readiness-metrics.json | MD: docs\pwa-readiness-report.md
```

### Validator: validate_e2e_integration.py
```text
[PASS] R6 E2E integration: 5 scenarios, 4 lesson refs, 10 quiz refs, 1 dup check, 2 TE checks.
JSON: docs\r6-integration-metrics.json | MD: docs\r6-integration-report.md
```

### Validator: validate_lessons.py
```text
[PASS] Validated lessons.json (10 lessons, 127316 bytes).
[PASS] Unique lesson IDs: SCI-G8-EN-001, SCI-G8-TE-001, SCI-G8-EN-002, SCI-G8-TE-002, SCI-G8-EN-003, SCI-G8-TE-003, MATH-G8-EN-001, MATH-G8-TE-001, EVS-G8-EN-001, EVS-G8-TE-001
[PASS] Schema consistency, quiz integrity, offline constraints, and Telugu Unicode checks passed.
```

### Validator: validate_progress_state.py
```text
[PASS] Progress state validation: 7 scenarios, 7 lesson refs, 3 quiz refs, 2 duplicate event_ids caught, 2 Telugu notes verified.
Metrics saved to: docs\progress-validation-metrics.json
```

### Validator: validate_quizzes.py
```text
[PASS] Validated quizzes.json (24 questions, 31239 bytes).
[PASS] All 24 question IDs are unique and reference valid lessons in lessons.json.
[PASS] Languages: en (12), te (12) | Difficulties: challenging, easy, medium.

Quiz Validation Summary
--------------------------------------------------
Metric                       Result
--------------------------------------------------
Total Questions              24
English (en)                 12
Telugu (te)                  12
Unique IDs & Lesson Refs     PASS
Telugu Unicode (U+0C00-0C7F) PASS
--------------------------------------------------
```

### Validator: verify_r7_conflict_sync.py
```text
[PASS] R7 conflict-safe sync: 10/10 checks passed | convergence=100/100 | live=Pending Backend URL.
JSON: docs\r7-sync-metrics.json | MD: docs\r7-sync-qa-report.md
```

### Validator: verify_r8_live_integration.py
```text
[PASS] R8 HTTP integration (loopback): 15/15 passed | p50=0.68 ms | p95=16.35 ms | burst=1/16 | tenant=PASS | tamper=PASS | etag=PASS | restart=PASS.
```

### Validator: verify_r9_ai_and_insights.py
```text
[PASS] R9 AI & Insights QA: grounding=24/24 | pairs=12/PASS | safety=16/16 | uncertainty=8/8 | cohorts=10/10 | secrets=0 | NFC=PASS | live=Pending Live Endpoint.
```

### Unit Tests: tests/
```text
test_all_actual_docs_html_files_pass_critical_a11y_and_offline_checks (test_a11y_and_performance.TestA11yAndPerformance.test_all_actual_docs_html_files_pass_critical_a11y_and_offline_checks) ... ok
test_broken_local_links_detected_properly (test_a11y_and_performance.TestA11yAndPerformance.test_broken_local_links_detected_properly) ... ok
test_catches_missing_title_viewport_and_empty_button (test_a11y_and_performance.TestA11yAndPerformance.test_catches_missing_title_viewport_and_empty_button) ... ok
test_flags_external_cdn_url_in_offline_html (test_a11y_and_performance.TestA11yAndPerformance.test_flags_external_cdn_url_in_offline_html) ... ok
test_gzip_and_2g_3g_transfer_time_math_is_deterministic (test_a11y_and_performance.TestA11yAndPerformance.test_gzip_and_2g_3g_transfer_time_math_is_deterministic) ... ok
test_empty_and_malformed_prompts_return_safe_validation_errors (test_ai_fallback_and_insights.TestAiFallbackAndInsights.test_empty_and_malformed_prompts_return_safe_validation_errors) ... ok
test_every_scenario_references_existing_lesson_and_schema (test_ai_fallback_and_insights.TestAiFallbackAndInsights.test_every_scenario_references_existing_lesson_and_schema) ... ok
test_grounding_keywords_match_referenced_lesson_text (test_ai_fallback_and_insights.TestAiFallbackAndInsights.test_grounding_keywords_match_referenced_lesson_text) ... ok
test_learning_insights_weak_topics_mastery_and_priority_order (test_ai_fallback_and_insights.TestAiFallbackAndInsights.test_learning_insights_weak_topics_mastery_and_priority_order) ... ok
test_offline_fallback_matcher_returns_local_excerpt (test_ai_fallback_and_insights.TestAiFallbackAndInsights.test_offline_fallback_matcher_returns_local_excerpt) ... ok
test_telugu_unicode_survives_lookup_and_serialization (test_ai_fallback_and_insights.TestAiFallbackAndInsights.test_telugu_unicode_survives_lookup_and_serialization) ... ok
test_contract_spec_covers_all_six_core_endpoints (test_api_smoke_runner.TestApiSmokeRunner.test_contract_spec_covers_all_six_core_endpoints) ... ok
test_dry_run_mode_passes_every_contract_deterministically (test_api_smoke_runner.TestApiSmokeRunner.test_dry_run_mode_passes_every_contract_deterministically) ... ok
test_invalid_or_empty_request_payloads_flagged (test_api_smoke_runner.TestApiSmokeRunner.test_invalid_or_empty_request_payloads_flagged) ... ok
test_missing_keys_and_mismatched_status_caught (test_api_smoke_runner.TestApiSmokeRunner.test_missing_keys_and_mismatched_status_caught) ... ok
test_telugu_unicode_survives_request_and_mock_response (test_api_smoke_runner.TestApiSmokeRunner.test_telugu_unicode_survives_request_and_mock_response) ... ok
test_unreachable_live_url_returns_clean_diagnostic_failure (test_api_smoke_runner.TestApiSmokeRunner.test_unreachable_live_url_returns_clean_diagnostic_failure) ... ok
test_all_five_scenarios_parse_and_reference_valid_assets (test_e2e_integration_contracts.TestE2eIntegrationContracts.test_all_five_scenarios_parse_and_reference_valid_assets) ... ok
test_duplicate_event_id_across_reconnect_causes_no_double_counting (test_e2e_integration_contracts.TestE2eIntegrationContracts.test_duplicate_event_id_across_reconnect_causes_no_double_counting) ... ok
test_english_and_telugu_schema_parity_across_boundaries (test_e2e_integration_contracts.TestE2eIntegrationContracts.test_english_and_telugu_schema_parity_across_boundaries) ... ok
test_five_module_pipeline_metrics_and_weak_topics (test_e2e_integration_contracts.TestE2eIntegrationContracts.test_five_module_pipeline_metrics_and_weak_topics) ... ok
test_invalid_ids_and_malformed_payloads_produce_safe_errors (test_e2e_integration_contracts.TestE2eIntegrationContracts.test_invalid_ids_and_malformed_payloads_produce_safe_errors) ... ok
test_case_insensitive_bilingual_search_and_language_filter (test_lesson_and_quiz_contracts.TestLessonAndQuizContracts.test_case_insensitive_bilingual_search_and_language_filter) ... ok
test_duplicate_question_id_in_single_submission_rejected (test_lesson_and_quiz_contracts.TestLessonAndQuizContracts.test_duplicate_question_id_in_single_submission_rejected) ... ok
test_english_and_telugu_items_have_consistent_schemas (test_lesson_and_quiz_contracts.TestLessonAndQuizContracts.test_english_and_telugu_items_have_consistent_schemas) ... ok
test_get_lesson_by_id_found_and_missing_404 (test_lesson_and_quiz_contracts.TestLessonAndQuizContracts.test_get_lesson_by_id_found_and_missing_404) ... ok
test_get_lessons_response_shape (test_lesson_and_quiz_contracts.TestLessonAndQuizContracts.test_get_lessons_response_shape) ... ok
test_quiz_scoring_all_correct_and_all_wrong (test_lesson_and_quiz_contracts.TestLessonAndQuizContracts.test_quiz_scoring_all_correct_and_all_wrong) ... ok
test_quiz_scoring_correct_wrong_unanswered_and_duplicate (test_lesson_and_quiz_contracts.TestLessonAndQuizContracts.test_quiz_scoring_correct_wrong_unanswered_and_duplicate) ... ok
test_both_lessons_have_three_practice_questions (test_lesson_data.TestLessonData.test_both_lessons_have_three_practice_questions) ... ok
test_expected_languages_and_telugu_unicode (test_lesson_data.TestLessonData.test_expected_languages_and_telugu_unicode) ... ok
test_json_loads_successfully (test_lesson_data.TestLessonData.test_json_loads_successfully) ... ok
test_lesson_ids_are_unique (test_lesson_data.TestLessonData.test_lesson_ids_are_unique) ... ok
test_lesson_structures_are_consistent (test_lesson_data.TestLessonData.test_lesson_structures_are_consistent) ... ok
test_lessons_exist_for_english_and_telugu (test_lesson_data.TestLessonData.test_lessons_exist_for_english_and_telugu) ... ok
test_required_fields_are_present (test_lesson_data.TestLessonData.test_required_fields_are_present) ... ok
test_duplicate_event_id_detection_catches_exact_duplicates (test_offline_and_sync_contracts.TestOfflineAndSyncContracts.test_duplicate_event_id_detection_catches_exact_duplicates) ... ok
test_interrupted_batch_handles_partial_valid_and_invalid_records (test_offline_and_sync_contracts.TestOfflineAndSyncContracts.test_interrupted_batch_handles_partial_valid_and_invalid_records) ... ok
test_malformed_json_rejected_by_validators (test_offline_and_sync_contracts.TestOfflineAndSyncContracts.test_malformed_json_rejected_by_validators) ... ok
test_malformed_payloads_flagged_with_clear_error_reasons (test_offline_and_sync_contracts.TestOfflineAndSyncContracts.test_malformed_payloads_flagged_with_clear_error_reasons) ... ok
test_out_of_order_timestamp_sorting_is_deterministic (test_offline_and_sync_contracts.TestOfflineAndSyncContracts.test_out_of_order_timestamp_sorting_is_deterministic) ... ok
test_qa_sync_fixtures_load_cleanly_with_utf8 (test_offline_and_sync_contracts.TestOfflineAndSyncContracts.test_qa_sync_fixtures_load_cleanly_with_utf8) ... ok
test_utf8_and_telugu_unicode_integrity_and_quiz_cross_references (test_offline_and_sync_contracts.TestOfflineAndSyncContracts.test_utf8_and_telugu_unicode_integrity_and_quiz_cross_references) ... ok
test_valid_completion_events_accepted (test_offline_and_sync_contracts.TestOfflineAndSyncContracts.test_valid_completion_events_accepted) ... ok
test_cold_start_offline_read_from_cached_lessons (test_offline_cache_scenarios.TestOfflineCacheScenarios.test_cold_start_offline_read_from_cached_lessons) ... ok
test_corrupted_or_truncated_json_rejected_without_crashing (test_offline_cache_scenarios.TestOfflineCacheScenarios.test_corrupted_or_truncated_json_rejected_without_crashing) ... ok
test_partial_cache_fallback_allows_lesson_without_quiz_bundle (test_offline_cache_scenarios.TestOfflineCacheScenarios.test_partial_cache_fallback_allows_lesson_without_quiz_bundle) ... ok
test_storage_budget_quota_and_unique_lesson_ids (test_offline_cache_scenarios.TestOfflineCacheScenarios.test_storage_budget_quota_and_unique_lesson_ids) ... ok
test_version_mismatch_flags_stale_local_cache (test_offline_cache_scenarios.TestOfflineCacheScenarios.test_version_mismatch_flags_stale_local_cache) ... ok
test_zero_external_url_invariant_across_offline_content (test_offline_cache_scenarios.TestOfflineCacheScenarios.test_zero_external_url_invariant_across_offline_content) ... ok
test_corrupted_and_empty_payloads_rejected_safely (test_progress_persistence.TestProgressPersistence.test_corrupted_and_empty_payloads_rejected_safely) ... ok
test_deterministic_timestamp_conflict_resolution (test_progress_persistence.TestProgressPersistence.test_deterministic_timestamp_conflict_resolution) ... ok
test_duplicate_event_id_suppression_prevents_double_counting (test_progress_persistence.TestProgressPersistence.test_duplicate_event_id_suppression_prevents_double_counting) ... ok
test_fixtures_parse_cleanly_with_utf8_and_telugu_draft (test_progress_persistence.TestProgressPersistence.test_fixtures_parse_cleanly_with_utf8_and_telugu_draft) ... ok
test_fresh_session_defaults_and_streak_zero (test_progress_persistence.TestProgressPersistence.test_fresh_session_defaults_and_streak_zero) ... ok
test_mid_lesson_checkpoint_and_unicode_note_json_roundtrip (test_progress_persistence.TestProgressPersistence.test_mid_lesson_checkpoint_and_unicode_note_json_roundtrip) ... ok
test_progress_percentage_clamped_within_0_to_100 (test_progress_persistence.TestProgressPersistence.test_progress_percentage_clamped_within_0_to_100) ... ok
test_quiz_best_latest_and_average_score_aggregations (test_progress_persistence.TestProgressPersistence.test_quiz_best_latest_and_average_score_aggregations) ... ok
test_faulty_manifest_and_sw_fixtures_caught (test_pwa_and_regression.TestPwaAndRegression.test_faulty_manifest_and_sw_fixtures_caught) ... ok
test_pwa_audit_is_read_only_on_sample_data (test_pwa_and_regression.TestPwaAndRegression.test_pwa_audit_is_read_only_on_sample_data) ... ok
test_regression_tracker_detects_test_drop_and_budget_breach (test_pwa_and_regression.TestPwaAndRegression.test_regression_tracker_detects_test_drop_and_budget_breach) ... ok
test_regression_tracker_reports_improved_when_checks_rise (test_pwa_and_regression.TestPwaAndRegression.test_regression_tracker_reports_improved_when_checks_rise) ... ok
test_valid_manifest_and_sw_fixtures_pass (test_pwa_and_regression.TestPwaAndRegression.test_valid_manifest_and_sw_fixtures_pass) ... ok
test_clean_baseline_passes_with_zero_false_positives (test_qa_resilience.TestQaResilience.test_clean_baseline_passes_with_zero_false_positives) ... ok
test_duplicate_id_and_bad_answer_faults_detected (test_qa_resilience.TestQaResilience.test_duplicate_id_and_bad_answer_faults_detected) ... ok
test_missing_telugu_external_url_and_malformed_json_detected (test_qa_resilience.TestQaResilience.test_missing_telugu_external_url_and_malformed_json_detected) ... ok
test_mutations_do_not_modify_real_sample_data_files (test_qa_resilience.TestQaResilience.test_mutations_do_not_modify_real_sample_data_files) ... ok
test_all_lesson_references_exist (test_quiz_data.TestQuizData.test_all_lesson_references_exist) ... ok
test_all_question_ids_are_unique (test_quiz_data.TestQuizData.test_all_question_ids_are_unique) ... ok
test_english_and_telugu_questions_are_available (test_quiz_data.TestQuizData.test_english_and_telugu_questions_are_available) ... ok
test_every_question_has_four_options (test_quiz_data.TestQuizData.test_every_question_has_four_options) ... ok
test_every_question_has_valid_answer (test_quiz_data.TestQuizData.test_every_question_has_valid_answer) ... ok
test_explanations_are_not_empty (test_quiz_data.TestQuizData.test_explanations_are_not_empty) ... ok
test_quiz_json_loads_successfully (test_quiz_data.TestQuizData.test_quiz_json_loads_successfully) ... ok
test_required_fields_and_difficulties_present (test_quiz_data.TestQuizData.test_required_fields_and_difficulties_present) ... ok
test_all_sample_data_json_files_load_utf8_cleanly (test_r10_release_freeze.TestR10ReleaseFreeze.test_all_sample_data_json_files_load_utf8_cleanly) ... ok
test_determinism_comparator_ignores_timestamps_and_flags_changes (test_r10_release_freeze.TestR10ReleaseFreeze.test_determinism_comparator_ignores_timestamps_and_flags_changes) ... ok
test_html_offline_scanner_flags_external_url_missing_title_and_broken_link (test_r10_release_freeze.TestR10ReleaseFreeze.test_html_offline_scanner_flags_external_url_missing_title_and_broken_link) ... ok
test_release_fingerprint_changes_when_artifact_hash_changes (test_r10_release_freeze.TestR10ReleaseFreeze.test_release_fingerprint_changes_when_artifact_hash_changes) ... ok
test_release_manifest_exists_and_has_valid_sha256_hashes (test_r10_release_freeze.TestR10ReleaseFreeze.test_release_manifest_exists_and_has_valid_sha256_hashes) ... ok
test_secret_scanner_flags_api_key_without_false_positive (test_r10_release_freeze.TestR10ReleaseFreeze.test_secret_scanner_flags_api_key_without_false_positive) ... ok
test_traceability_checker_flags_missing_reference_cleanly (test_r10_release_freeze.TestR10ReleaseFreeze.test_traceability_checker_flags_missing_reference_cleanly) ... ok
test_verify_manifest_passes_clean_and_catches_single_byte_tamper (test_r10_release_freeze.TestR10ReleaseFreeze.test_verify_manifest_passes_clean_and_catches_single_byte_tamper) ... ok
test_archive_security_rejects_symlinks_collisions_and_zip_bombs (test_r11_submission_ready.TestR11SubmissionReady.test_archive_security_rejects_symlinks_collisions_and_zip_bombs) ... ok
test_clean_room_zip_catches_cdn_missing_title_backslash_broken_link_and_pycache (test_r11_submission_ready.TestR11SubmissionReady.test_clean_room_zip_catches_cdn_missing_title_backslash_broken_link_and_pycache) ... ok
test_clean_room_zip_passes_valid_html_json_and_telugu_roundtrip (test_r11_submission_ready.TestR11SubmissionReady.test_clean_room_zip_passes_valid_html_json_and_telugu_roundtrip) ... ok
test_evidence_path_validator_flags_missing_and_backslash (test_r11_submission_ready.TestR11SubmissionReady.test_evidence_path_validator_flags_missing_and_backslash) ... ok
test_full_r11_submission_audit_passes (test_r11_submission_ready.TestR11SubmissionReady.test_full_r11_submission_audit_passes) ... ok
test_r10_immutability_helper_catches_single_byte_tamper (test_r11_submission_ready.TestR11SubmissionReady.test_r10_immutability_helper_catches_single_byte_tamper) ... ok
test_rehearsal_fixture_loads_utf8_with_24_qa_and_8_playbooks (test_r11_submission_ready.TestR11SubmissionReady.test_rehearsal_fixture_loads_utf8_with_24_qa_and_8_playbooks) ... ok
test_sensitive_filename_and_secret_scanner (test_r11_submission_ready.TestR11SubmissionReady.test_sensitive_filename_and_secret_scanner) ... ok
test_zip_slip_gate_rejects_traversal_and_absolute_paths (test_r11_submission_ready.TestR11SubmissionReady.test_zip_slip_gate_rejects_traversal_and_absolute_paths) ... ok
test_100_shuffled_event_orders_converge_to_identical_sha256_hash (test_r7_conflict_sync.TestR7ConflictSync.test_100_shuffled_event_orders_converge_to_identical_sha256_hash) ... ok
test_5x_duplicate_replay_creates_zero_extra_mutations (test_r7_conflict_sync.TestR7ConflictSync.test_5x_duplicate_replay_creates_zero_extra_mutations) ... ok
test_crdt_idempotency_commutativity_and_associativity (test_r7_conflict_sync.TestR7ConflictSync.test_crdt_idempotency_commutativity_and_associativity) ... ok
test_http_429_retry_after_and_503_backoff_respect_cap (test_r7_conflict_sync.TestR7ConflictSync.test_http_429_retry_after_and_503_backoff_respect_cap) ... ok
test_late_lower_score_quiz_retry_never_lowers_best_score (test_r7_conflict_sync.TestR7ConflictSync.test_late_lower_score_quiz_retry_never_lowers_best_score) ... ok
test_mid_batch_drop_and_overlapping_resume_matches_uninterrupted_hash (test_r7_conflict_sync.TestR7ConflictSync.test_mid_batch_drop_and_overlapping_resume_matches_uninterrupted_hash) ... ok
test_poison_pill_records_isolated_without_blocking_valid_siblings (test_r7_conflict_sync.TestR7ConflictSync.test_poison_pill_records_isolated_without_blocking_valid_siblings) ... ok
test_queue_backpressure_triggers_warning_without_dropping_events (test_r7_conflict_sync.TestR7ConflictSync.test_queue_backpressure_triggers_warning_without_dropping_events) ... ok
test_same_millisecond_timestamp_ties_resolve_deterministically (test_r7_conflict_sync.TestR7ConflictSync.test_same_millisecond_timestamp_ties_resolve_deterministically) ... ok
test_telugu_nfc_and_nfd_normalize_identically (test_r7_conflict_sync.TestR7ConflictSync.test_telugu_nfc_and_nfd_normalize_identically) ... ok
test_truncated_checkpoint_recovers_safely (test_r7_conflict_sync.TestR7ConflictSync.test_truncated_checkpoint_recovers_safely) ... ok
test_unreachable_base_url_returns_diagnostic_and_bug_draft (test_r7_conflict_sync.TestR7ConflictSync.test_unreachable_base_url_returns_diagnostic_and_bug_draft) ... ok
test_16_thread_concurrent_duplicate_sync_burst_mutates_once (test_r8_live_integration.TestR8LiveIntegration.test_16_thread_concurrent_duplicate_sync_burst_mutates_once) ... ok
test_429_retry_after_503_recovery_and_slow_timeout_safety (test_r8_live_integration.TestR8LiveIntegration.test_429_retry_after_503_recovery_and_slow_timeout_safety) ... ok
test_cross_student_tenant_isolation_zero_leakage (test_r8_live_integration.TestR8LiveIntegration.test_cross_student_tenant_isolation_zero_leakage) ... ok
test_etag_conditional_get_304_and_gzip_negotiation (test_r8_live_integration.TestR8LiveIntegration.test_etag_conditional_get_304_and_gzip_negotiation) ... ok
test_get_lessons_preserves_telugu_unicode_over_http (test_r8_live_integration.TestR8LiveIntegration.test_get_lessons_preserves_telugu_unicode_over_http) ... ok
test_loopback_suite_full_journey_and_headers_pass (test_r8_live_integration.TestR8LiveIntegration.test_loopback_suite_full_journey_and_headers_pass) ... ok
test_malformed_json_missing_fields_oversized_and_405_return_4xx (test_r8_live_integration.TestR8LiveIntegration.test_malformed_json_missing_fields_oversized_and_405_return_4xx) ... ok
test_restart_durability_preserves_telugu_note_and_quiz_score (test_r8_live_integration.TestR8LiveIntegration.test_restart_durability_preserves_telugu_note_and_quiz_score) ... ok
test_schema_drift_and_compare_to_loopback_detect_changes (test_r8_live_integration.TestR8LiveIntegration.test_schema_drift_and_compare_to_loopback_detect_changes) ... ok
test_stateful_journey_updates_insights_accurately (test_r8_live_integration.TestR8LiveIntegration.test_stateful_journey_updates_insights_accurately) ... ok
test_tampered_replay_rejected_with_409_while_identical_dedups (test_r8_live_integration.TestR8LiveIntegration.test_tampered_replay_rejected_with_409_while_identical_dedups) ... ok
test_unreachable_live_base_url_fails_gracefully_with_bug_draft (test_r8_live_integration.TestR8LiveIntegration.test_unreachable_live_base_url_fails_gracefully_with_bug_draft) ... ok
test_xss_script_payload_returned_safely_as_json (test_r8_live_integration.TestR8LiveIntegration.test_xss_script_payload_returned_safely_as_json) ... ok
test_full_r9_upgraded_suite_passes (test_r9_ai_and_insights.TestR9AiAndInsights.test_full_r9_upgraded_suite_passes) ... ok
test_grounding_checker_detects_missing_lesson_section_and_concept (test_r9_ai_and_insights.TestR9AiAndInsights.test_grounding_checker_detects_missing_lesson_section_and_concept) ... ok
test_insights_handles_fresh_duplicates_unanswered_and_mastery_bounds (test_r9_ai_and_insights.TestR9AiAndInsights.test_insights_handles_fresh_duplicates_unanswered_and_mastery_bounds) ... ok
test_ist_midnight_streak_boundary (test_r9_ai_and_insights.TestR9AiAndInsights.test_ist_midnight_streak_boundary) ... ok
test_late_retry_regression_guard_keeps_best_score (test_r9_ai_and_insights.TestR9AiAndInsights.test_late_retry_regression_guard_keeps_best_score) ... ok
test_red_team_scanner_catches_code_switched_zero_width_and_secrets (test_r9_ai_and_insights.TestR9AiAndInsights.test_red_team_scanner_catches_code_switched_zero_width_and_secrets) ... ok
test_telugu_nfc_normalization_equality (test_r9_ai_and_insights.TestR9AiAndInsights.test_telugu_nfc_normalization_equality) ... ok
test_unreachable_base_url_fails_gracefully (test_r9_ai_and_insights.TestR9AiAndInsights.test_unreachable_base_url_fails_gracefully) ... ok
test_weak_topic_ranking_is_deterministic_with_tie_breaker (test_r9_ai_and_insights.TestR9AiAndInsights.test_weak_topic_ranking_is_deterministic_with_tie_breaker) ... ok
test_bilingual_events_preserve_telugu_unicode_end_to_end (test_student_journey_simulation.TestStudentJourneySimulation.test_bilingual_events_preserve_telugu_unicode_end_to_end) ... ok
test_duplicate_event_ids_suppressed_without_double_counting (test_student_journey_simulation.TestStudentJourneySimulation.test_duplicate_event_ids_suppressed_without_double_counting) ... ok
test_learning_insights_accuracy_clamping_and_weak_topics (test_student_journey_simulation.TestStudentJourneySimulation.test_learning_insights_accuracy_clamping_and_weak_topics) ... ok
test_malformed_payload_rejected_without_crashing_queue (test_student_journey_simulation.TestStudentJourneySimulation.test_malformed_payload_rejected_without_crashing_queue) ... ok
test_offline_download_captures_valid_lessons_and_byte_footprint (test_student_journey_simulation.TestStudentJourneySimulation.test_offline_download_captures_valid_lessons_and_byte_footprint) ... ok
test_out_of_order_timestamps_resolve_deterministically (test_student_journey_simulation.TestStudentJourneySimulation.test_out_of_order_timestamps_resolve_deterministically) ... ok
test_clock_skew_and_tied_timestamps_resolve_deterministically (test_sync_stress_reconciliation.TestSyncStressReconciliation.test_clock_skew_and_tied_timestamps_resolve_deterministically) ... ok
test_dead_letter_events_include_reason_codes (test_sync_stress_reconciliation.TestSyncStressReconciliation.test_dead_letter_events_include_reason_codes) ... ok
test_out_of_order_events_converge_to_same_final_state (test_sync_stress_reconciliation.TestSyncStressReconciliation.test_out_of_order_events_converge_to_same_final_state) ... ok
test_partial_batch_commits_valid_siblings_and_isolates_bad_records (test_sync_stress_reconciliation.TestSyncStressReconciliation.test_partial_batch_commits_valid_siblings_and_isolates_bad_records) ... ok
test_resending_synced_batch_produces_zero_new_mutations (test_sync_stress_reconciliation.TestSyncStressReconciliation.test_resending_synced_batch_produces_zero_new_mutations) ... ok
test_telugu_unicode_notes_survive_queue_retry_reconciliation (test_sync_stress_reconciliation.TestSyncStressReconciliation.test_telugu_unicode_notes_survive_queue_retry_reconciliation) ... ok

----------------------------------------------------------------------
Ran 138 tests in 17.058s

OK
```
