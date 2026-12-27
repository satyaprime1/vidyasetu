# VidyaSetu – Round 8 Upgraded Live HTTP Integration QA Report

- **Generated (UTC):** `2026-12-27T06:58:14Z`
- **Mode:** `loopback` (`loopback://127.0.0.1:<ephemeral>`)
- **Overall Status:** `PASS` (`14/14` endpoints passed, `0` warned, `0` failed)
- **Latency (ms):** min `0.52` | p50 `0.58` | p95 `13.05` | max `13.05`
- **10-Thread Concurrent Sync Burst:** `PASS` (`1/10` mutated, `9` deduplicated, `5xx=0`)
- **UTF-8 Telugu:** `PASS` | **CORS:** `PASS` | **nosniff:** `PASS`
- **Merge Readiness:** `Loopback Ready (Pending Backend Merge)`

## 1. Stateful 6-Step Student Journey

| Step | Stage | Case ID | Status |
| ---: | :--- | :--- | :--- |
| 1 | Lessons | `R8-HTTP-01` | **PASS** |
| 2 | Detail | `R8-HTTP-02` | **PASS** |
| 3 | Progress | `R8-HTTP-04` | **PASS** |
| 4 | Sync | `R8-HTTP-06` | **PASS** |
| 5 | Insights | `R8-HTTP-07` | **PASS** |
| 6 | Assistant | `R8-HTTP-08` | **PASS** |

## 2. Endpoint Results & p50/p95 Latency

| ID | Method & Path | Expected | Actual | p50 (ms) | p95 (ms) | Budget (ms) | Status | Notes |
| :--- | :--- | :--- | :--- | ---: | ---: | ---: | :--- | :--- |
| `R8-HTTP-01` | `GET /api/lessons` | `[200]` | `200` | 11.23 | 11.23 | 600 | **PASS** | OK |
| `R8-HTTP-02` | `GET /api/lessons/SCI-G8-TE-001` | `[200]` | `200` | 0.63 | 0.63 | 500 | **PASS** | OK |
| `R8-HTTP-03` | `GET /api/lessons/NO-SUCH-LESSON-999` | `[404]` | `404` | 0.64 | 0.64 | 500 | **PASS** | OK |
| `R8-HTTP-04` | `POST /api/progress` | `[200, 201]` | `201` | 0.58 | 0.58 | 600 | **PASS** | OK |
| `R8-HTTP-05` | `POST /api/progress` | `[400]` | `400` | 0.54 | 0.54 | 500 | **PASS** | OK |
| `R8-HTTP-06` | `POST /api/sync` | `[200]` | `200` | 0.94 | 13.05 | 950 | **PASS** | OK |
| `R8-HTTP-07` | `GET /api/insights` | `[200]` | `200` | 0.57 | 0.57 | 600 | **PASS** | OK |
| `R8-HTTP-08` | `POST /api/assistant` | `[200, 503]` | `200` | 0.52 | 0.52 | 3200 | **PASS** | OK |
| `R8-HTTP-09` | `POST /api/assistant` | `[200, 503]` | `200` | 0.55 | 0.55 | 3200 | **PASS** | OK |
| `R8-HTTP-10` | `POST /api/assistant` | `[400]` | `400` | 0.52 | 0.52 | 500 | **PASS** | OK |
| `R8-HTTP-11` | `POST /api/sync` | `[400]` | `400` | 0.55 | 0.55 | 500 | **PASS** | OK |
| `R8-HTTP-12` | `DELETE /api/lessons` | `[405]` | `405` | 6.82 | 6.82 | 500 | **PASS** | OK |
| `R8-HTTP-13` | `POST /api/progress` | `[200, 201]` | `201` | 0.68 | 0.68 | 600 | **PASS** | OK |
| `R8-HTTP-14` | `OPTIONS /api/sync` | `[200, 204]` | `200` | 0.52 | 0.52 | 400 | **PASS** | OK |

## 3. CORS & Security Header Matrix

| Case | Endpoint | Content-Type | Access-Control-Allow-Origin | X-Content-Type-Options |
| :--- | :--- | :--- | :--- | :--- |
| `R8-HTTP-01` | `GET /api/lessons` | `application/json; charset=utf-8` | `http://localhost:5173` | `nosniff` |
| `R8-HTTP-02` | `GET /api/lessons/SCI-G8-TE-001` | `application/json; charset=utf-8` | `http://localhost:5173` | `nosniff` |
| `R8-HTTP-03` | `GET /api/lessons/NO-SUCH-LESSON-999` | `application/json; charset=utf-8` | `http://localhost:5173` | `nosniff` |
| `R8-HTTP-04` | `POST /api/progress` | `application/json; charset=utf-8` | `http://localhost:5173` | `nosniff` |
| `R8-HTTP-05` | `POST /api/progress` | `application/json; charset=utf-8` | `http://localhost:5173` | `nosniff` |
| `R8-HTTP-06` | `POST /api/sync` | `application/json; charset=utf-8` | `http://localhost:5173` | `nosniff` |
| `R8-HTTP-07` | `GET /api/insights` | `application/json; charset=utf-8` | `http://localhost:5173` | `nosniff` |
| `R8-HTTP-08` | `POST /api/assistant` | `application/json; charset=utf-8` | `http://localhost:5173` | `nosniff` |
| `R8-HTTP-09` | `POST /api/assistant` | `application/json; charset=utf-8` | `http://localhost:5173` | `nosniff` |
| `R8-HTTP-10` | `POST /api/assistant` | `application/json; charset=utf-8` | `http://localhost:5173` | `nosniff` |
| `R8-HTTP-11` | `POST /api/sync` | `application/json; charset=utf-8` | `http://localhost:5173` | `nosniff` |
| `R8-HTTP-12` | `DELETE /api/lessons` | `application/json; charset=utf-8` | `http://localhost:5173` | `nosniff` |
| `R8-HTTP-13` | `POST /api/progress` | `application/json; charset=utf-8` | `http://localhost:5173` | `nosniff` |
| `R8-HTTP-14` | `OPTIONS /api/sync` | `application/json; charset=utf-8` | `http://localhost:5173` | `nosniff` |

## 4. Live Backend Re-Run Command (For Charan / Satya)

```powershell
python -B scripts/verify_r8_live_integration.py --base-url http://localhost:5000
```