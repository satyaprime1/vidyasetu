# VidyaSetu – Accessibility, Telugu Typography & Low-Bandwidth Performance Report

- **Generated (UTC):** `2026-12-27T13:14:25Z`
- **Overall Status:** `PASS` (`13` HTML files audited, `14` JSON files benchmarked)
- **Core Learning Bundle (`lessons.json` + `quizzes.json`):** `156.32 KB` raw → **`29.54 KB` gzipped** (`81.1%` savings)
- **Core Bundle Estimated Download Time (gzipped):** Slow 2G (`50 kbps`): **`4.84s`** | Regular 3G (`400 kbps`): **`0.60s`** | Fast 4G (`4 Mbps`): **`0.061s`**

## 1. Accessibility & Offline Safety Audit (`docs/*.html`)

| File | Status | `<h1>` | Empty Buttons | Unlabeled Inputs | External URLs | Telugu Script |
| :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| `docs/ai-fallback-qa-simulator.html` | PASS | 1 | 0 | 0 | 0 | Yes |
| `docs/bilingual-glossary.html` | PASS | 1 | 0 | 0 | 0 | Yes |
| `docs/content-preview.html` | PASS | 1 | 0 | 0 | 0 | Yes |
| `docs/qa-dashboard.html` | PASS | 1 | 0 | 0 | 0 | — |
| `docs/qa-portal.html` | PASS | 1 | 0 | 0 | 0 | — |
| `docs/r10-judge-command-center.html` | PASS | 1 | 0 | 0 | 0 | — |
| `docs/r11-judge-qa-cheatsheet.html` | PASS | 1 | 0 | 0 | 0 | Yes |
| `docs/r7-conflict-timeline.html` | PASS | 1 | 0 | 0 | 0 | — |
| `docs/r8-integration-dashboard.html` | PASS | 1 | 0 | 0 | 0 | — |
| `docs/r9-insights-dashboard.html` | PASS | 1 | 0 | 0 | 0 | — |
| `docs/student-progress-demo.html` | PASS | 1 | 0 | 0 | 0 | Yes |
| `docs/study-packet.html` | PASS | 1 | 0 | 0 | 0 | Yes |
| `docs/sync-qa-visualizer.html` | PASS | 1 | 0 | 0 | 0 | — |

## 2. Gzip Compression & 2G/3G/4G Load-Time Benchmark

| File | Raw | Gzip | Savings | Slow 2G (50 kbps) | Regular 3G (400 kbps) | Fast 4G (4 Mbps) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `docs/ai-fallback-qa-simulator.html` | 47.04 KB | 8.09 KB | 82.8% | 1.33s | 0.17s | 0.017s |
| `docs/bilingual-glossary.html` | 44.28 KB | 7.18 KB | 83.8% | 1.18s | 0.15s | 0.015s |
| `docs/content-preview.html` | 214.95 KB | 31.93 KB | 85.1% | 5.23s | 0.65s | 0.065s |
| `docs/qa-dashboard.html` | 11.82 KB | 3.29 KB | 72.1% | 0.54s | 0.07s | 0.007s |
| `docs/qa-portal.html` | 21.51 KB | 5.22 KB | 75.7% | 0.86s | 0.11s | 0.011s |
| `docs/r10-judge-command-center.html` | 21.41 KB | 5.83 KB | 72.8% | 0.95s | 0.12s | 0.012s |
| `docs/r11-judge-qa-cheatsheet.html` | 55.33 KB | 11.30 KB | 79.6% | 1.85s | 0.23s | 0.023s |
| `docs/r7-conflict-timeline.html` | 33.07 KB | 5.94 KB | 82.0% | 0.97s | 0.12s | 0.012s |
| `docs/r8-integration-dashboard.html` | 57.51 KB | 9.12 KB | 84.2% | 1.49s | 0.19s | 0.019s |
| `docs/r9-insights-dashboard.html` | 40.30 KB | 5.96 KB | 85.2% | 0.98s | 0.12s | 0.012s |
| `docs/student-progress-demo.html` | 8.38 KB | 2.81 KB | 66.5% | 0.46s | 0.06s | 0.006s |
| `docs/study-packet.html` | 79.23 KB | 14.28 KB | 82.0% | 2.34s | 0.29s | 0.029s |
| `docs/sync-qa-visualizer.html` | 21.99 KB | 3.27 KB | 85.1% | 0.54s | 0.07s | 0.007s |
| `sample_data/ai_fallback_eval_bank.json` | 25.09 KB | 5.45 KB | 78.3% | 0.89s | 0.11s | 0.011s |
| `sample_data/api_contract_expectations.json` | 4.36 KB | 1.36 KB | 68.8% | 0.22s | 0.03s | 0.003s |
| `sample_data/e2e_integration_scenarios.json` | 5.10 KB | 1.38 KB | 72.9% | 0.23s | 0.03s | 0.003s |
| `sample_data/lessons.json` | 125.81 KB | 23.77 KB | 81.1% | 3.90s | 0.49s | 0.049s |
| `sample_data/offline_cache_scenarios.json` | 2.37 KB | 1.04 KB | 56.1% | 0.17s | 0.02s | 0.002s |
| `sample_data/progress_persistence_scenarios.json` | 5.85 KB | 1.83 KB | 68.7% | 0.30s | 0.04s | 0.004s |
| `sample_data/pwa_audit_fixtures.json` | 1.57 KB | 0.73 KB | 53.5% | 0.12s | 0.01s | 0.001s |
| `sample_data/qa_sync_fixtures.json` | 4.47 KB | 1.11 KB | 75.2% | 0.18s | 0.02s | 0.002s |
| `sample_data/quizzes.json` | 30.51 KB | 5.77 KB | 81.1% | 0.95s | 0.12s | 0.012s |
| `sample_data/r11_judge_qa_and_rehearsal.json` | 16.81 KB | 5.74 KB | 65.9% | 0.94s | 0.12s | 0.012s |
| `sample_data/r7_sync_edge_cases.json` | 12.22 KB | 2.72 KB | 77.8% | 0.45s | 0.06s | 0.006s |
| `sample_data/r8_live_integration_matrix.json` | 14.91 KB | 3.33 KB | 77.7% | 0.55s | 0.07s | 0.007s |
| `sample_data/r9_ai_safety_and_insights.json` | 27.28 KB | 5.67 KB | 79.2% | 0.93s | 0.12s | 0.012s |
| `sample_data/sync_stress_scenarios.json` | 16.91 KB | 2.16 KB | 87.2% | 0.35s | 0.04s | 0.004s |
