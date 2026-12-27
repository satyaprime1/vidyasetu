# VidyaSetu – Round 7 Conflict-Safe Sync QA Report

- **Generated (UTC):** `2026-12-27T04:43:42Z`
- **Overall Status:** `PASS` (`6/6` fixture checks passed)
- **Live HTTP `/api/sync` Check:** `Pending Backend URL`

## 1. Automated Sync Certification Table
| Scenario | Status | Detail |
| :--- | :--- | :--- |
| R7-SYNC-001: 5x duplicate replay | **PASS** | `accepted=1, deduplicated=4` |
| R7-SYNC-002: Mid-batch drop + overlap resume | **PASS** | `accepted=6, overlap_dedup=1` |
| R7-SYNC-003: Multi-device conflict & tie-break | **PASS** | `status=completed` |
| R7-SYNC-004: +/-15m clock-skew protection | **PASS** | `status=completed, best_score=3` |
| R7-SYNC-005: Dead-letter isolation | **PASS** | `accepted=2, rejected=3` |
| R7-SYNC-006: Telugu UTF-8 byte-for-byte | **PASS** | `bytes=204, dedup=1` |

## 2. Manual Verification Checklist (When Backend/Frontend Merge)
- **Charan (`POST /api/sync`):** Verify SQLite enforces `UNIQUE(event_id)` on `5x` replay burst and isolates malformed envelopes without failing valid siblings.
- **Nihitha (Offline Queue):** Verify IndexedDB `sync_queue` retains events across mid-batch drop and marks only acknowledged events `synced`.
