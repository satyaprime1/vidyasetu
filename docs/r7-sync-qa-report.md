# VidyaSetu – Round 7 Final-Hour Conflict-Safe Sync QA Report

- **Generated (UTC):** `2026-12-27T06:58:14Z`
- **Overall Status:** `PASS` (`10/10` checks passed)
- **SHA-256 Convergence Proof:** **`100/100` seeds converged** → `621e8c9a4d642b69957a267225695018ddf6419fa7669ff99c10c1eb4a10c5d7`
- **CRDT Laws:** Idempotency `PASS` | Commutativity `PASS` | Associativity `PASS`
- **Telugu NFC Normalization:** `PASS` | **Checkpoint Recovery:** `PASS` | **Backpressure:** `WARN_SAFE`
- **Live HTTP `/api/sync` Check:** `Pending Backend URL`

## 1. Automated Sync Certification Table
| Scenario | Status | Detail |
| :--- | :--- | :--- |
| R7-SYNC-001: 5x duplicate replay | **PASS** | `accepted=1, dedup=4` |
| R7-SYNC-002: 10-event drop + overlap resume | **PASS** | `hash=a81c41f8d838919f, overlap_dedup=3` |
| CRDT: Idempotency/Commutativity/Associativity | **PASS** | `idem=True, comm=True, assoc=True` |
| R7-SYNC-004: Clock skew & ms tie-break | **PASS** | `status=completed, conflicts=6` |
| R7-SYNC-005: Quiz best_score monotonicity | **PASS** | `best_score=3` |
| R7-SYNC-006: Telugu NFC normalization | **PASS** | `nfc_eq_nfd=True, bytes=204` |
| R7-SYNC-007: Poison-pill dead-letter isolation | **PASS** | `accepted=2, dead_letter=6` |
| R7-SYNC-008: HTTP 429/503 Retry-After backoff | **PASS** | `429(Retry-After=2s) -> 503(4s) -> 200 OK (cap 30s)` |
| R7-SYNC-009: Checkpoint recovery & backpressure | **PASS** | `RECOVERED_FROM_TRUNCATED_CHECKPOINT, WARN_SAFE` |
| CONV-100: 100-seed order-independence | **PASS** | `100/100 seeds hash=621e8c9a4d642b69` |

## 2. Network Fault Profile Breakdown
| Profile | Timeline Events |
| :--- | ---: |
| `mid_tunnel_cutoff` | 15 |
| `proxy_replay_storm` | 13 |
| `village_2g_flap` | 13 |

## 3. Dead-Letter Isolation Diagnostics
| Event ID | Reason Code | Detail |
| :--- | :--- | :--- |
| `<null>` | `ERR_NULL_PAYLOAD` | Null event payload rejected. |
| `<missing>` | `ERR_MISSING_EVENT_ID` | Missing or empty event_id. |
| `r7-bad-ts` | `ERR_BAD_TIMESTAMP` | Invalid ISO-8601 UTC timestamp 'not-a-timestamp'. |
| `r7-bad-lesson` | `ERR_UNKNOWN_LESSON` | Unknown lesson_id 'UNKNOWN-R7-999'. |
| `r7-bad-type` | `ERR_INVALID_TYPE` | score must be int, got str. |
| `r7-oversized` | `ERR_OVERSIZED_NOTE` | Note length 10500 exceeds 10000 chars. |

## 5. Manual Verification Checklist (When Backend/Frontend Merge)
- **Charan (`POST /api/sync`):** Enforce `UNIQUE(event_id)`, honor `429 Retry-After`, reject malformed/`null`/wrong-type records, and preserve `best_score` monotonically.
- **Nihitha (Offline Queue):** Recover safely from truncated checkpoints, normalize Telugu notes to NFC, warn above `80%` queue capacity, and apply capped exponential backoff.
