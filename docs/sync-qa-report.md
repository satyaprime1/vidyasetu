# VidyaSetu – Sync Stress QA Report

- **Generated (UTC):** `2026-12-27T13:18:20Z`
- **Overall Status:** `PASS`
- **Dataset:** `sample_data/sync_stress_scenarios.json` (`4` batches, `45` queued events)

## 1. Reconciliation Summary
| Metric | Count |
| :--- | ---: |
| Total Trace Rows (incl. simulated retry pass) | 50 |
| Accepted (Clean) | 27 |
| Deduplicated (`IDEMPOTENT_SKIP`) | 13 |
| Conflict Resolved (`MONOTONIC` / `TIE_BREAK`) | 4 |
| Rejected (Dead-Letter) | 6 |
| Unique Accepted `event_id`s | 31 |
| Telugu Unicode Notes Intact | 4 |

## 2. Invariant Checks
| Invariant | Result |
| :--- | :--- |
| `atLeast40Events` | PASS |
| `zeroDuplicateIdsAccepted` | PASS |
| `deadLetterCapturedBadRecords` | PASS |
| `conflictsResolvedDeterministically` | PASS |
| `teluguUnicodeNotesPreserved` | PASS |
