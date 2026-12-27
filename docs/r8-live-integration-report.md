# VidyaSetu – Round 8 Live HTTP Integration QA Report

- **Generated (UTC):** `2026-12-27T06:44:03Z`
- **Mode:** `loopback` (`loopback://127.0.0.1:<ephemeral>`)
- **Overall Status:** `PASS` (`11/11` passed, `0` warned, `0` failed)
- **Latency (ms):** min `0.47` | avg `2.91` | max `15.72`
- **UTF-8 Telugu:** `PASS` | **CORS Headers:** `PASS` | **Idempotency Replay:** `PASS`
- **Merge Readiness:** `Loopback Ready (Pending Backend Merge)`

## 1. Endpoint Results

| ID | Method & Path | Expected | Actual | Latency (ms) | Threshold (ms) | Status | Notes |
| :--- | :--- | :--- | :--- | ---: | ---: | :--- | :--- |
| `R8-HTTP-01` | `GET /api/lessons` | `[200]` | `200` | 10.86 | 500 | **PASS** | OK |
| `R8-HTTP-02` | `GET /api/lessons/SCI-G8-TE-001` | `[200]` | `200` | 0.92 | 400 | **PASS** | OK |
| `R8-HTTP-03` | `GET /api/lessons/NO-SUCH-LESSON-999` | `[404]` | `404` | 15.72 | 400 | **PASS** | OK |
| `R8-HTTP-04` | `POST /api/progress` | `[200, 201]` | `201` | 0.77 | 500 | **PASS** | OK |
| `R8-HTTP-05` | `POST /api/progress` | `[400]` | `400` | 0.57 | 400 | **PASS** | OK |
| `R8-HTTP-06` | `POST /api/sync` | `[200]` | `200` | 0.56 | 800 | **PASS** | OK |
| `R8-HTTP-07` | `GET /api/insights` | `[200]` | `200` | 0.48 | 500 | **PASS** | OK |
| `R8-HTTP-08` | `POST /api/assistant` | `[200, 503]` | `200` | 0.49 | 3000 | **PASS** | OK |
| `R8-HTTP-09` | `POST /api/assistant` | `[200, 503]` | `200` | 0.47 | 3000 | **PASS** | OK |
| `R8-HTTP-10` | `POST /api/assistant` | `[400]` | `400` | 0.54 | 400 | **PASS** | OK |
| `R8-HTTP-11` | `POST /api/sync` | `[400]` | `400` | 0.63 | 400 | **PASS** | OK |

## 2. Live Backend Re-Run Command (For Charan / Satya)

```powershell
python -B scripts/verify_r8_live_integration.py --base-url http://localhost:5000
```