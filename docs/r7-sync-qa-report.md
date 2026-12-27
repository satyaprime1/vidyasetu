# VidyaSetu – Round 7 Conflict-Safe Sync QA Report

- **Generated (UTC):** `2026-12-27T05:02:48Z`
- **Overall Status:** `PASS` (`9/9` checks passed)
- **Order-Independence Convergence:** **`20/20` seeds** → canonical SHA-256 prefix `61f8a97dfae2bb6d`
- **Live HTTP `/api/sync` Check:** `Pending Backend URL`

## 1. Automated Sync Certification Table
| Scenario | Status | Detail |
| :--- | :--- | :--- |
| R7-SYNC-001: 5x duplicate replay | **PASS** | `accepted=1, dedup=4` |
| R7-SYNC-002: 8-event drop + overlap resume | **PASS** | `hash=a5de5244f2624b41, overlap_dedup=2` |
| R7-SYNC-003: Multi-device conflict & tie-break | **PASS** | `status=completed, conflicts=2` |
| R7-SYNC-004: +/-15m clock-skew guard | **PASS** | `best_score=3, conflicts=3` |
| R7-SYNC-005: Quiz best_score monotonicity | **PASS** | `best_score=3` |
| R7-SYNC-006: Poison-pill dead-letter isolation | **PASS** | `accepted=2, dead_letter=5` |
| R7-SYNC-007: Telugu UTF-8 byte-for-byte | **PASS** | `bytes=204, dedup=1` |
| R7-SYNC-008: Retry/backoff schedule | **PASS** | `3 attempts, cap=30s, final=200 OK` |
| CONV-20: 20-seed order-independence | **PASS** | `20/20 seeds hash=61f8a97dfae2bb6d` |

## 2. Dead-Letter Isolation Table
| Event ID | Reason Code | Detail |
| :--- | :--- | :--- |
| `<invalid>` | `ERR_NON_OBJECT` | Non-object envelope rejected. |
| `<missing>` | `ERR_MISSING_EVENT_ID` | Missing or empty event_id. |
| `r7-bad-ts` | `ERR_BAD_TIMESTAMP` | Invalid ISO-8601 UTC timestamp 'not-a-timestamp'. |
| `r7-bad-lesson` | `ERR_UNKNOWN_LESSON` | Unknown lesson_id 'UNKNOWN-R7-999'. |
| `r7-oversized` | `ERR_OVERSIZED_NOTE` | Note length 10500 exceeds 10000 chars. |

## 3. Manual Verification Checklist (When Backend/Frontend Merge)
- **Charan (`POST /api/sync`):** Enforce `UNIQUE(event_id)`, validate ISO-8601 UTC timestamps, reject notes `>10,000` chars, and isolate malformed envelopes without failing valid siblings.
- **Nihitha (Offline Queue):** Retain events across mid-batch drops, apply exponential backoff (`1s -> 2s -> ...` capped at `30s`), and mark only acknowledged events `synced`.
