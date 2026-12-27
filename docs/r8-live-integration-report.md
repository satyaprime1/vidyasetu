# VidyaSetu – Round 8 Maximum-Strength Live HTTP Integration Report

- **Generated (UTC):** `2026-12-27T13:18:03Z`
- **Mode:** `loopback` (`loopback://127.0.0.1:<ephemeral>`)
- **Overall Status:** `PASS` (`15/15` endpoints passed, `0` warned, `0` failed)
- **Contract SHA-256 Fingerprint:** `df512477e182df8f93de663fa6a0e8e288a3af86870d813ea4e1bf19feea6ab3`
- **Latency (ms):** min `0.56` | p50 `1.19` | p95 `19.88` | max `19.88`
- **16-Thread Burst:** `PASS` (`1/16` mutated) | **Tenant Isolation:** `PASS` | **Tamper Guard:** `PASS`
- **ETag/Gzip:** `PASS` (`304` saved `89,325` B) | **Restart Durability:** `PASS` | **429/503 Retry:** `PASS` | **Timeout Safety:** `PASS`
- **Merge Readiness:** `Loopback Ready (Pending Backend Merge)`

## 1. Endpoint Results, p50/p95 Latency & Wire Budgets

| ID | Method & Path | Expected | Actual | p50 / p95 (ms) | Raw / Gzip (B) | 2G / 3G (s) | Status |
| :--- | :--- | :--- | :--- | ---: | ---: | ---: | :--- |
| `R8-HTTP-01` | `GET /api/lessons` | `[200]` | `200` | 19.88 / 19.88 | 113,175 / 23,850 | 3.816 / 0.477 | **PASS** |
| `R8-HTTP-02` | `GET /api/lessons/SCI-G8-TE-001` | `[200]` | `200` | 10.26 / 10.26 | 18,423 / 3,531 | 0.565 / 0.071 | **PASS** |
| `R8-HTTP-03` | `GET /api/lessons/NO-SUCH-LESSON-999` | `[404]` | `404` | 11.53 / 11.53 | 51 / 71 | 0.011 / 0.001 | **PASS** |
| `R8-HTTP-04` | `POST /api/progress` | `[200, 201]` | `201` | 13.63 / 13.63 | 117 / 114 | 0.018 / 0.002 | **PASS** |
| `R8-HTTP-05` | `POST /api/progress` | `[400]` | `400` | 1.19 / 1.19 | 52 / 72 | 0.012 / 0.001 | **PASS** |
| `R8-HTTP-06` | `POST /api/sync` | `[200]` | `200` | 0.59 / 1.12 | 135 / 130 | 0.021 / 0.003 | **PASS** |
| `R8-HTTP-07` | `GET /api/insights` | `[200]` | `200` | 13.29 / 13.29 | 425 / 312 | 0.050 / 0.006 | **PASS** |
| `R8-HTTP-08` | `POST /api/assistant` | `[200, 503]` | `200` | 1.07 / 1.07 | 1,330 / 568 | 0.091 / 0.011 | **PASS** |
| `R8-HTTP-09` | `POST /api/assistant` | `[200, 503]` | `200` | 0.61 / 0.61 | 356 / 255 | 0.041 / 0.005 | **PASS** |
| `R8-HTTP-10` | `POST /api/assistant` | `[400]` | `400` | 0.58 / 0.58 | 50 / 70 | 0.011 / 0.001 | **PASS** |
| `R8-HTTP-11` | `POST /api/sync` | `[400]` | `400` | 0.62 / 0.62 | 104 / 114 | 0.018 / 0.002 | **PASS** |
| `R8-HTTP-12` | `DELETE /api/lessons` | `[405]` | `405` | 0.56 / 0.56 | 59 / 79 | 0.013 / 0.002 | **PASS** |
| `R8-HTTP-13` | `POST /api/progress` | `[200, 201]` | `201` | 1.24 / 1.24 | 132 / 142 | 0.023 / 0.003 | **PASS** |
| `R8-HTTP-14` | `OPTIONS /api/sync` | `[200, 204]` | `200` | 12.57 / 12.57 | 12 / 32 | 0.005 / 0.001 | **PASS** |
| `R8-HTTP-15` | `POST /api/progress` | `[400, 413]` | `413` | 11.68 / 11.68 | 64 / 84 | 0.013 / 0.002 | **PASS** |

## 2. Live Backend Re-Run Command (For Charan / Satya)

```powershell
python -B scripts/verify_r8_live_integration.py --base-url http://localhost:5000 --compare-to-loopback
```