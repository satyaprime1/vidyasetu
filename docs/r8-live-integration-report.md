# VidyaSetu – Round 8 Maximum-Strength Live HTTP Integration Report

- **Generated (UTC):** `2026-12-27T07:21:27Z`
- **Mode:** `loopback` (`loopback://127.0.0.1:<ephemeral>`)
- **Overall Status:** `PASS` (`15/15` endpoints passed, `0` warned, `0` failed)
- **Contract SHA-256 Fingerprint:** `df512477e182df8f93de663fa6a0e8e288a3af86870d813ea4e1bf19feea6ab3`
- **Latency (ms):** min `0.53` | p50 `0.96` | p95 `20.54` | max `20.54`
- **16-Thread Burst:** `PASS` (`1/16` mutated) | **Tenant Isolation:** `PASS` | **Tamper Guard:** `PASS`
- **ETag/Gzip:** `PASS` (`304` saved `89,325` B) | **Restart Durability:** `PASS` | **429/503 Retry:** `PASS` | **Timeout Safety:** `PASS`
- **Merge Readiness:** `Loopback Ready (Pending Backend Merge)`

## 1. Endpoint Results, p50/p95 Latency & Wire Budgets

| ID | Method & Path | Expected | Actual | p50 / p95 (ms) | Raw / Gzip (B) | 2G / 3G (s) | Status |
| :--- | :--- | :--- | :--- | ---: | ---: | ---: | :--- |
| `R8-HTTP-01` | `GET /api/lessons` | `[200]` | `200` | 20.33 / 20.33 | 113,175 / 23,850 | 3.816 / 0.477 | **PASS** |
| `R8-HTTP-02` | `GET /api/lessons/SCI-G8-TE-001` | `[200]` | `200` | 8.95 / 8.95 | 18,423 / 3,531 | 0.565 / 0.071 | **PASS** |
| `R8-HTTP-03` | `GET /api/lessons/NO-SUCH-LESSON-999` | `[404]` | `404` | 0.95 / 0.95 | 51 / 71 | 0.011 / 0.001 | **PASS** |
| `R8-HTTP-04` | `POST /api/progress` | `[200, 201]` | `201` | 20.54 / 20.54 | 117 / 114 | 0.018 / 0.002 | **PASS** |
| `R8-HTTP-05` | `POST /api/progress` | `[400]` | `400` | 14.13 / 14.13 | 52 / 72 | 0.012 / 0.001 | **PASS** |
| `R8-HTTP-06` | `POST /api/sync` | `[200]` | `200` | 1.34 / 16.48 | 135 / 130 | 0.021 / 0.003 | **PASS** |
| `R8-HTTP-07` | `GET /api/insights` | `[200]` | `200` | 11.38 / 11.38 | 425 / 312 | 0.050 / 0.006 | **PASS** |
| `R8-HTTP-08` | `POST /api/assistant` | `[200, 503]` | `200` | 0.96 / 0.96 | 1,330 / 568 | 0.091 / 0.011 | **PASS** |
| `R8-HTTP-09` | `POST /api/assistant` | `[200, 503]` | `200` | 0.82 / 0.82 | 356 / 255 | 0.041 / 0.005 | **PASS** |
| `R8-HTTP-10` | `POST /api/assistant` | `[400]` | `400` | 0.53 / 0.53 | 50 / 70 | 0.011 / 0.001 | **PASS** |
| `R8-HTTP-11` | `POST /api/sync` | `[400]` | `400` | 0.67 / 0.67 | 104 / 114 | 0.018 / 0.002 | **PASS** |
| `R8-HTTP-12` | `DELETE /api/lessons` | `[405]` | `405` | 0.60 / 0.60 | 59 / 79 | 0.013 / 0.002 | **PASS** |
| `R8-HTTP-13` | `POST /api/progress` | `[200, 201]` | `201` | 1.28 / 1.28 | 132 / 142 | 0.023 / 0.003 | **PASS** |
| `R8-HTTP-14` | `OPTIONS /api/sync` | `[200, 204]` | `200` | 0.74 / 0.74 | 12 / 32 | 0.005 / 0.001 | **PASS** |
| `R8-HTTP-15` | `POST /api/progress` | `[400, 413]` | `413` | 0.83 / 0.83 | 64 / 84 | 0.013 / 0.002 | **PASS** |

## 2. Live Backend Re-Run Command (For Charan / Satya)

```powershell
python -B scripts/verify_r8_live_integration.py --base-url http://localhost:5000 --compare-to-loopback
```