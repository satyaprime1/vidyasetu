# VidyaSetu – Round 7 Enhanced Conflict-Safe Sync QA Report

- **Generated (UTC):** `2026-12-27T05:23:19Z`
- **Overall Status:** `PASS` (`10/10` checks passed)
- **SHA-256 Convergence Proof:** **`50/50` seeds converged** → `b434ba879d876a3f52cd653491e462b926bca48ad000e8b5e7dc5bfd0d289ac8`
- **CRDT Merge Invariants:** Commutativity `PASS` | Self-Merge Idempotency `PASS`
- **Queue Backpressure:** `WARN_SAFE` (`84.0%` bytes, `84.0%` events, zero silent drops)
- **Live HTTP `/api/sync` Check:** `Pending Backend URL`

## 1. Automated Sync Certification Table
| Scenario | Status | Detail |
| :--- | :--- | :--- |
| R7-SYNC-001: 5x duplicate replay | **PASS** | `accepted=1, dedup=4` |
| R7-SYNC-002: 8-event drop + overlap resume | **PASS** | `hash=00f24ab097b854a9, overlap_dedup=2` |
| CRDT: Commutativity & self-merge | **PASS** | `comm=True, self_merge=True` |
| R7-SYNC-004: Clock skew & ms tie-break | **PASS** | `status=completed, conflicts=6` |
| R7-SYNC-005: Quiz best_score monotonicity | **PASS** | `best_score=3` |
| R7-SYNC-006: Poison-pill dead-letter isolation | **PASS** | `accepted=2, dead_letter=5` |
| R7-SYNC-007: Telugu UTF-8 byte-for-byte | **PASS** | `bytes=204, dedup=1` |
| R7-SYNC-008: Retry/backoff schedule | **PASS** | `3 attempts, cap=30s, final=200 OK` |
| R7-SYNC-009: Queue backpressure safety | **PASS** | `WARN_SAFE (84.0% bytes, 84.0% events)` |
| CONV-50: 50-seed order-independence | **PASS** | `50/50 seeds hash=b434ba879d876a3f` |

## 2. Network Fault Profile Breakdown
| Profile | Timeline Events |
| :--- | ---: |
| `mid_tunnel_cutoff` | 12 |
| `proxy_replay_storm` | 12 |
| `village_2g_flap` | 11 |

## 3. Dead-Letter Isolation Diagnostics
| Event ID | Reason Code | Detail |
| :--- | :--- | :--- |
| `<null>` | `ERR_NULL_PAYLOAD` | Null event payload rejected. |
| `<missing>` | `ERR_MISSING_EVENT_ID` | Missing or empty event_id. |
| `r7-bad-ts` | `ERR_BAD_TIMESTAMP` | Invalid ISO-8601 UTC timestamp 'not-a-timestamp'. |
| `r7-bad-lesson` | `ERR_UNKNOWN_LESSON` | Unknown lesson_id 'UNKNOWN-R7-999'. |
| `r7-oversized` | `ERR_OVERSIZED_NOTE` | Note length 10500 exceeds 10000 chars. |

## 5. Manual Verification Checklist (When Backend/Frontend Merge)
- **Charan (`POST /api/sync`):** Enforce `UNIQUE(event_id)`, reject `null`/malformed envelopes with explicit error codes, and preserve `best_score` monotonically.
- **Nihitha (Offline Queue):** Apply capped exponential backoff (`1s -> 2s -> ...` max `30s`), warn above `80%` queue capacity without silently dropping events, and keep Telugu UTF-8 intact.
