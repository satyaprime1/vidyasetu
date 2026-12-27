"""Round 8 Upgraded Live + Loopback HTTP Integration, Concurrency & Security Runner (stdlib only)."""

import argparse
import concurrent.futures
import json
import math
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
LESSONS_PATH = ROOT_DIR / "sample_data" / "lessons.json"
QUIZZES_PATH = ROOT_DIR / "sample_data" / "quizzes.json"
MATRIX_PATH = ROOT_DIR / "sample_data" / "r8_live_integration_matrix.json"
METRICS_PATH = ROOT_DIR / "docs" / "r8-integration-metrics.json"
REPORT_PATH = ROOT_DIR / "docs" / "r8-live-integration-report.md"

TELUGU_RE = re.compile(r"[\u0C00-\u0C7F]")
ISO_UTC_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$")
ALLOWED_ASSISTANT_MODES = {"live_ai", "offline_fallback", "local_fallback"}


def _percentile(values, pct):
    """Nearest-rank percentile for a non-empty list of floats."""
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = max(0, min(len(ordered) - 1, math.ceil((pct / 100.0) * len(ordered)) - 1))
    return round(ordered[idx], 2)


def _matches_type(value, expected_type):
    if expected_type == "int":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected_type == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected_type == "str":
        return isinstance(value, str)
    if expected_type == "list":
        return isinstance(value, list)
    if expected_type == "dict":
        return isinstance(value, dict)
    if expected_type == "bool":
        return isinstance(value, bool)
    return True


def detect_schema_drift(payload, required_keys, expected_types=None):
    """Return a list of schema drift issues (missing keys or mismatched field types)."""
    issues = []
    if not isinstance(payload, dict):
        return ["Response root is not a JSON object."]
    for key in required_keys or []:
        if key not in payload:
            issues.append(f"Missing required key '{key}'.")
    for key, exp_type in (expected_types or {}).items():
        if key in payload and not _matches_type(payload[key], exp_type):
            issues.append(
                f"Field '{key}' expected {exp_type}, got {type(payload[key]).__name__}."
            )
    return issues


def _has_telugu_unicode(obj):
    return bool(TELUGU_RE.search(json.dumps(obj, ensure_ascii=False)))


def _format_bug_draft(case_id, name, endpoint, status, details):
    return (
        f"### Bug Draft: [{case_id}] {name}\n"
        f"- **Severity:** `P0 - Blocker`\n"
        f"- **Module:** Live HTTP Integration (`{endpoint}`)\n"
        f"- **Actual Result:** HTTP `{status}` — {details}\n"
        f"- **Expected Result:** Contract status, UTF-8 JSON schema, CORS/security headers, and idempotency rules pass.\n"
        f"- **Network State:** Live/Loopback TCP HTTP check via `scripts/verify_r8_live_integration.py`.\n"
    )


def _create_reference_server(lessons, quizzes):
    """Create a thread-safe ephemeral loopback ThreadingHTTPServer reference mock."""
    lessons_by_id = {item["lessonId"]: item for item in lessons}
    valid_lesson_ids = set(lessons_by_id.keys())
    topics_by_lesson = {item["lessonId"]: item["topic"] for item in lessons}
    state_lock = threading.Lock()
    seen_event_ids = set()
    completed_lessons = set()
    quiz_attempts = {}

    class ReferenceHandler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):  # noqa: A002
            return

        def _send_json(self, status_code, payload):
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("X-Content-Type-Options", "nosniff")
            origin = self.headers.get("Origin")
            self.send_header("Access-Control-Allow-Origin", origin if origin else "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.end_headers()
            self.wfile.write(raw)

        def _read_json_body(self):
            length = int(self.headers.get("Content-Length", "0") or 0)
            raw = self.rfile.read(length) if length > 0 else b""
            if not raw:
                return None, "Empty request body."
            try:
                return json.loads(raw.decode("utf-8")), None
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                return None, f"Malformed JSON: {exc}"

        def _validate_and_apply_event(self, ev):
            if not isinstance(ev, dict):
                return "rejected", "ERR_NOT_OBJECT: event must be JSON object"
            event_id = ev.get("event_id")
            lesson_id = ev.get("lesson_id")
            if not isinstance(event_id, str) or not event_id.strip():
                return "rejected", "ERR_MISSING_EVENT_ID: event_id required"
            if not isinstance(lesson_id, str) or lesson_id not in valid_lesson_ids:
                return "rejected", f"ERR_UNKNOWN_LESSON: invalid lesson_id '{lesson_id}'"
            ts = ev.get("timestamp_utc")
            if ts is not None and (not isinstance(ts, str) or not ISO_UTC_RE.match(ts)):
                return "rejected", f"ERR_BAD_TIMESTAMP: invalid UTC timestamp '{ts}'"
            score = ev.get("score")
            max_score = ev.get("max_score")
            if score is not None or max_score is not None:
                if not _matches_type(score, "int") or not _matches_type(max_score, "int"):
                    return "rejected", "ERR_INVALID_SCORE_TYPE: score/max_score must be int"
                if max_score <= 0 or score < 0 or score > max_score:
                    return "rejected", "ERR_SCORE_RANGE: score must be within [0, max_score]"

            with state_lock:
                if event_id in seen_event_ids:
                    return "deduplicated", None
                seen_event_ids.add(event_id)
                if ev.get("status") == "completed":
                    completed_lessons.add(lesson_id)
                if score is not None and max_score is not None:
                    prev_best, prev_max = quiz_attempts.get(lesson_id, (0, max_score))
                    quiz_attempts[lesson_id] = (score, max_score) if score >= prev_best else (prev_best, prev_max)
                return "accepted", None

        def do_OPTIONS(self):  # noqa: N802
            self._send_json(200, {"ok": True})

        def do_DELETE(self):  # noqa: N802
            self._send_json(405, {"error": "Method DELETE is not allowed on this endpoint."})

        def do_GET(self):  # noqa: N802
            path = self.path.split("?", 1)[0]
            if path == "/api/lessons":
                self._send_json(200, {"count": len(lessons), "lessons": lessons})
                return
            if path.startswith("/api/lessons/"):
                lesson_id = path[len("/api/lessons/") :]
                lesson = lessons_by_id.get(lesson_id)
                if not lesson:
                    self._send_json(404, {"error": f"Lesson '{lesson_id}' not found."})
                    return
                self._send_json(200, {"lesson": lesson})
                return
            if path == "/api/insights":
                with state_lock:
                    total_lessons = max(len(lessons), 1)
                    done_count = len(completed_lessons)
                    pct = round(min(100.0, max(0.0, (done_count / total_lessons) * 100.0)), 2)
                    if quiz_attempts:
                        total_s = sum(pair[0] for pair in quiz_attempts.values())
                        total_m = sum(pair[1] for pair in quiz_attempts.values())
                        acc = round((total_s / max(total_m, 1)) * 100.0, 2)
                        weak = [
                            topics_by_lesson.get(lid, lid)
                            for lid, (sc, ms) in quiz_attempts.items()
                            if (sc / max(ms, 1)) * 100.0 < 70.0
                        ]
                    else:
                        acc = 0.0
                        weak = []
                self._send_json(
                    200,
                    {
                        "completed_count": done_count,
                        "completion_percent": pct,
                        "quiz_accuracy_percent": acc,
                        "weak_topics": weak,
                    },
                )
                return
            self._send_json(404, {"error": f"Unknown endpoint '{path}'."})

        def do_POST(self):  # noqa: N802
            path = self.path.split("?", 1)[0]
            body, err = self._read_json_body()
            if err:
                self._send_json(400, {"error": err})
                return
            if path == "/api/progress":
                outcome, reason = self._validate_and_apply_event(body)
                if outcome == "rejected":
                    self._send_json(400, {"error": reason})
                    return
                resp = {"status": outcome, "event_id": body["event_id"]}
                if "note" in body:
                    resp["note"] = body["note"]
                self._send_json(201 if outcome == "accepted" else 200, resp)
                return
            if path == "/api/sync":
                events = body.get("events") if isinstance(body, dict) else None
                if not isinstance(events, list):
                    self._send_json(400, {"error": "Field 'events' must be a JSON array."})
                    return
                accepted = deduplicated = rejected = 0
                errors = []
                for ev in events:
                    outcome, reason = self._validate_and_apply_event(ev)
                    if outcome == "accepted":
                        accepted += 1
                    elif outcome == "deduplicated":
                        deduplicated += 1
                    else:
                        rejected += 1
                        errors.append(reason)
                self._send_json(
                    200,
                    {
                        "accepted": accepted,
                        "deduplicated": deduplicated,
                        "rejected": rejected,
                        "errors": errors,
                    },
                )
                return
            if path == "/api/assistant":
                prompt = body.get("prompt") if isinstance(body, dict) else None
                if not isinstance(prompt, str) or not prompt.strip():
                    self._send_json(400, {"error": "Prompt cannot be empty or whitespace."})
                    return
                lang = body.get("language_code", "en")
                lesson = lessons_by_id.get(body.get("lesson_id"))
                if lang == "te":
                    summary = (
                        lesson.get("summary", "కిరణజన్య సంయోగక్రియలో మొక్కలు ఆక్సిజన్ విడుదల చేస్తాయి.")
                        if lesson
                        else "కిరణజన్య సంయోగక్రియలో మొక్కలు ఆక్సిజన్ విడుదల చేస్తాయి."
                    )
                    answer = f"[ఆఫ్‌లైన్ ఫాల్‌బ్యాక్] {summary}"
                else:
                    summary = (
                        lesson.get("summary", "Use inverse operations on both sides to isolate the variable x.")
                        if lesson
                        else "Use inverse operations on both sides to isolate the variable x."
                    )
                    answer = f"[Offline Fallback] {summary}"
                self._send_json(200, {"mode": "offline_fallback", "answer": answer})
                return
            self._send_json(404, {"error": f"Unknown endpoint '{path}'."})

    server = ThreadingHTTPServer(("127.0.0.1", 0), ReferenceHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread, f"http://127.0.0.1:{port}"


def _http_request(url, method, body_bytes=None, origin=None, timeout=3.0):
    headers = {"Accept": "application/json"}
    if origin:
        headers["Origin"] = origin
    if body_bytes is not None:
        headers["Content-Type"] = "application/json; charset=utf-8"
    req = urllib.request.Request(url, data=body_bytes, headers=headers, method=method)
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            hdrs = dict(resp.headers.items())
            code = resp.status
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        return code, hdrs, raw, elapsed_ms, None
    except urllib.error.HTTPError as exc:
        try:
            raw = exc.read()
            hdrs = dict(exc.headers.items())
            code = exc.code
        finally:
            exc.close()
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        return code, hdrs, raw, elapsed_ms, None
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        return 0, {}, b"", elapsed_ms, f"Connection error: {exc}"


def _header_get_ci(headers, name):
    target = name.lower()
    for k, v in headers.items():
        if k.lower() == target:
            return v
    return ""


def _run_concurrent_burst(target_base, burst_cfg, origin, timeout):
    """Fire N parallel identical POST /api/sync requests to prove thread-safe idempotency."""
    workers = int(burst_cfg.get("workers", 10))
    payload = {
        "events": [
            {
                "event_id": burst_cfg["event_id"],
                "lesson_id": burst_cfg["lesson_id"],
                "event_type": "lesson_status",
                "status": burst_cfg["status"],
                "note": burst_cfg["note"],
                "timestamp_utc": burst_cfg["timestamp_utc"],
            }
        ]
    }
    body_bytes = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    url = f"{target_base}/api/sync"

    def _worker(_idx):
        return _http_request(url, "POST", body_bytes=body_bytes, origin=origin, timeout=timeout)

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        outcomes = list(pool.map(_worker, range(workers)))

    total_accepted = 0
    total_dedup = 0
    server_errors = 0
    net_errors = 0
    latencies = []
    for code, _, raw, lat_ms, err in outcomes:
        latencies.append(lat_ms)
        if err:
            net_errors += 1
        elif code >= 500:
            server_errors += 1
        elif code == 200:
            data = json.loads(raw.decode("utf-8"))
            total_accepted += int(data.get("accepted", 0))
            total_dedup += int(data.get("deduplicated", 0))

    passed = (
        net_errors == 0
        and server_errors == 0
        and total_accepted == burst_cfg.get("expected_accepted", 1)
        and total_dedup == burst_cfg.get("expected_deduplicated", workers - 1)
    )
    return {
        "workers": workers,
        "accepted": total_accepted,
        "deduplicated": total_dedup,
        "serverErrors": server_errors,
        "networkErrors": net_errors,
        "p50Ms": _percentile(latencies, 50),
        "p95Ms": _percentile(latencies, 95),
        "status": "PASS" if passed else "FAIL",
    }


def run_integration_suite(mode="loopback", base_url=None, timeout=3.0, write_outputs=True):
    """Execute all R8 HTTP checks, stateful journey, security checks, and 10-thread burst."""
    matrix = json.loads(MATRIX_PATH.read_text(encoding="utf-8"))
    lessons = json.loads(LESSONS_PATH.read_text(encoding="utf-8"))["lessons"]
    quizzes = json.loads(QUIZZES_PATH.read_text(encoding="utf-8"))["questions"]

    effective_mode = "live" if base_url else mode
    server = None
    thread = None
    target_base = base_url.rstrip("/") if base_url else None
    if effective_mode == "loopback":
        server, thread, target_base = _create_reference_server(lessons, quizzes)

    origin = f"http://{matrix.get('corsTestOrigin', 'localhost:5173')}"
    results = []
    bug_drafts = []
    schema_drift_findings = []
    header_matrix = []
    utf8_ok_all = True
    cors_ok_all = True
    nosniff_ok_all = True
    idempotency_ok = True
    all_latencies = []

    try:
        for case in matrix["cases"]:
            url = f"{target_base}{case['path']}"
            if "raw_body" in case:
                body_bytes = case["raw_body"].encode("utf-8")
            elif case.get("request_body") is not None:
                body_bytes = json.dumps(case["request_body"], ensure_ascii=False).encode("utf-8")
            else:
                body_bytes = None

            status_code, headers, raw, latency_ms, net_err = _http_request(
                url, case["method"], body_bytes=body_bytes, origin=origin, timeout=timeout
            )
            case_latencies = [latency_ms]
            issues = []
            warnings = []
            payload = None
            content_type = _header_get_ci(headers, "Content-Type").lower()
            acao = _header_get_ci(headers, "Access-Control-Allow-Origin")
            nosniff = _header_get_ci(headers, "X-Content-Type-Options").lower()

            if net_err:
                issues.append(net_err)
            else:
                if status_code not in case["expected_status_codes"]:
                    issues.append(f"Expected status {case['expected_status_codes']}, got {status_code}.")
                if "application/json" not in content_type:
                    issues.append(f"Expected application/json Content-Type, got '{content_type}'.")
                if case.get("check_utf8_charset") and "utf-8" not in content_type:
                    utf8_ok_all = False
                    warnings.append(f"Missing charset=utf-8 in Content-Type ('{content_type}').")
                if case.get("check_cors") and not acao:
                    cors_ok_all = False
                    warnings.append("Missing Access-Control-Allow-Origin header.")
                if case.get("check_nosniff") and nosniff != "nosniff":
                    nosniff_ok_all = False
                    warnings.append(f"Advisory: X-Content-Type-Options missing or '{nosniff}'.")

                try:
                    decoded = raw.decode("utf-8")
                    payload = json.loads(decoded)
                except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                    issues.append(f"Response is not valid UTF-8 JSON: {exc}")

                if payload is not None:
                    drift = detect_schema_drift(
                        payload, case.get("required_response_keys"), case.get("expected_types")
                    )
                    if drift:
                        issues.extend(drift)
                        schema_drift_findings.append({"case_id": case["id"], "issues": drift})

                    if case.get("check_telugu_unicode") and not _has_telugu_unicode(payload):
                        utf8_ok_all = False
                        issues.append("Expected Telugu Unicode (U+0C00-U+0C7F) missing in response.")

                    if case.get("check_bilingual_parity") and isinstance(payload.get("lessons"), list):
                        en_cnt = sum(1 for item in payload["lessons"] if item.get("languageCode") == "en")
                        te_cnt = sum(1 for item in payload["lessons"] if item.get("languageCode") == "te")
                        if en_cnt != te_cnt or en_cnt == 0:
                            issues.append(f"Bilingual parity mismatch: en={en_cnt}, te={te_cnt}.")

                    if case.get("check_insights_bounds"):
                        cp = payload.get("completion_percent", -1)
                        qa = payload.get("quiz_accuracy_percent", -1)
                        if not (0 <= cp <= 100) or not (0 <= qa <= 100):
                            issues.append(f"Insights out of [0,100]: completion={cp}, accuracy={qa}.")

                    if case.get("check_xss_safe_json"):
                        if "text/html" in content_type or "<script>" not in payload.get("note", ""):
                            issues.append("XSS safety check failed: note must return safely encoded inside JSON.")

                    if case.get("check_assistant_mode"):
                        mode_val = payload.get("mode", "")
                        if mode_val not in ALLOWED_ASSISTANT_MODES:
                            warnings.append(f"Unexpected assistant mode '{mode_val}'.")

                    replay_count = int(case.get("replay_count", 1))
                    if case.get("check_idempotency_replay") and replay_count > 1:
                        for _ in range(replay_count - 1):
                            st_r, _, raw_r, lat_r, err_r = _http_request(
                                url, case["method"], body_bytes=body_bytes, origin=origin, timeout=timeout
                            )
                            case_latencies.append(lat_r)
                            if err_r or st_r != 200:
                                idempotency_ok = False
                                issues.append(f"Replay call failed: status={st_r}, err={err_r}")
                            else:
                                pr = json.loads(raw_r.decode("utf-8"))
                                if pr.get("accepted", 1) != 0 or pr.get("deduplicated", 0) < 1:
                                    idempotency_ok = False
                                    issues.append(
                                        f"Replay not idempotent: accepted={pr.get('accepted')}, deduplicated={pr.get('deduplicated')}."
                                    )

            p50_ms = _percentile(case_latencies, 50)
            p95_ms = _percentile(case_latencies, 95)
            all_latencies.extend(case_latencies)
            p95_budget = case.get("p95_budget_ms", case["max_latency_ms"])
            if p95_ms > p95_budget:
                warnings.append(f"p95 latency {p95_ms:.1f} ms exceeded budget {p95_budget} ms.")

            outcome = "FAIL" if issues else ("WARN" if warnings else "PASS")
            if issues:
                bug_drafts.append(
                    _format_bug_draft(
                        case["id"], case["name"], f"{case['method']} {case['path']}", status_code, "; ".join(issues)
                    )
                )

            header_matrix.append(
                {
                    "id": case["id"],
                    "endpoint": f"{case['method']} {case['path']}",
                    "contentType": content_type or "-",
                    "allowOrigin": acao or "-",
                    "nosniff": nosniff or "-",
                }
            )
            results.append(
                {
                    "id": case["id"],
                    "name": case["name"],
                    "category": case["category"],
                    "method": case["method"],
                    "path": case["path"],
                    "expectedStatusCodes": case["expected_status_codes"],
                    "actualStatusCode": status_code,
                    "latencyMs": round(max(case_latencies), 2),
                    "p50Ms": p50_ms,
                    "p95Ms": p95_ms,
                    "thresholdMs": case["max_latency_ms"],
                    "p95BudgetMs": p95_budget,
                    "status": outcome,
                    "issues": issues,
                    "warnings": warnings,
                    "description": case["description"],
                }
            )

        burst_result = _run_concurrent_burst(target_base, matrix["concurrentBurst"], origin, timeout)
        if burst_result["status"] != "PASS":
            idempotency_ok = False
            bug_drafts.append(
                _format_bug_draft(
                    "R8-BURST-10",
                    "10-Thread Concurrent Duplicate Sync Burst",
                    "POST /api/sync",
                    0,
                    f"accepted={burst_result['accepted']}, deduplicated={burst_result['deduplicated']}, 5xx={burst_result['serverErrors']}, netErr={burst_result['networkErrors']}",
                )
            )
    finally:
        if server is not None:
            server.shutdown()
            server.server_close()
        if thread is not None:
            thread.join(timeout=2.0)

    by_id = {r["id"]: r["status"] for r in results}
    journey_strip = [
        {"step": js["step"], "label": js["label"], "caseId": js["caseId"], "status": by_id.get(js["caseId"], "FAIL")}
        for js in matrix.get("journeySteps", [])
    ]

    passed = sum(1 for r in results if r["status"] in ("PASS", "WARN"))
    failed = sum(1 for r in results if r["status"] == "FAIL")
    warned = sum(1 for r in results if r["status"] == "WARN")
    overall_ok = failed == 0 and burst_result["status"] == "PASS"

    frontend_exists = (ROOT_DIR / "frontend").exists()
    backend_exists = (ROOT_DIR / "backend").exists()
    merge_readiness = (
        "Live Verified"
        if (effective_mode == "live" and overall_ok)
        else ("Loopback Ready (Pending Backend Merge)" if not backend_exists else "Ready for Live Re-Run")
    )

    metrics = {
        "schemaVersion": "1.1.0",
        "generatedUtc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "mode": effective_mode,
        "targetBaseUrl": target_base if effective_mode == "live" else "loopback://127.0.0.1:<ephemeral>",
        "overallStatus": "PASS" if overall_ok else "FAIL",
        "frontendPresent": frontend_exists,
        "backendPresent": backend_exists,
        "mergeReadiness": merge_readiness,
        "totalChecks": len(results),
        "passedChecks": passed,
        "warnedChecks": warned,
        "failedChecks": failed,
        "latencyMs": {
            "min": round(min(all_latencies), 2) if all_latencies else 0.0,
            "avg": round(sum(all_latencies) / len(all_latencies), 2) if all_latencies else 0.0,
            "p50": _percentile(all_latencies, 50),
            "p95": _percentile(all_latencies, 95),
            "max": round(max(all_latencies), 2) if all_latencies else 0.0,
        },
        "utf8TeluguOk": utf8_ok_all,
        "corsHeadersOk": cors_ok_all,
        "nosniffHeadersOk": nosniff_ok_all,
        "idempotencyOk": idempotency_ok,
        "concurrentBurst": burst_result,
        "journeyStrip": journey_strip,
        "headerMatrix": header_matrix,
        "schemaDriftFindings": schema_drift_findings,
        "results": results,
        "bugDrafts": bug_drafts,
    }

    if write_outputs:
        METRICS_PATH.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
        lines = [
            "# VidyaSetu – Round 8 Upgraded Live HTTP Integration QA Report",
            "",
            f"- **Generated (UTC):** `{metrics['generatedUtc']}`",
            f"- **Mode:** `{effective_mode}` (`{metrics['targetBaseUrl']}`)",
            f"- **Overall Status:** `{metrics['overallStatus']}` (`{passed}/{len(results)}` endpoints passed, `{warned}` warned, `{failed}` failed)",
            f"- **Latency (ms):** min `{metrics['latencyMs']['min']}` | p50 `{metrics['latencyMs']['p50']}` | p95 `{metrics['latencyMs']['p95']}` | max `{metrics['latencyMs']['max']}`",
            f"- **10-Thread Concurrent Sync Burst:** `{burst_result['status']}` (`{burst_result['accepted']}/{burst_result['workers']}` mutated, `{burst_result['deduplicated']}` deduplicated, `5xx={burst_result['serverErrors']}`)",
            f"- **UTF-8 Telugu:** `{'PASS' if utf8_ok_all else 'FAIL'}` | **CORS:** `{'PASS' if cors_ok_all else 'WARN'}` | **nosniff:** `{'PASS' if nosniff_ok_all else 'WARN'}`",
            f"- **Merge Readiness:** `{merge_readiness}`",
            "",
            "## 1. Stateful 6-Step Student Journey",
            "",
            "| Step | Stage | Case ID | Status |",
            "| ---: | :--- | :--- | :--- |",
        ]
        for js in journey_strip:
            lines.append(f"| {js['step']} | {js['label']} | `{js['caseId']}` | **{js['status']}** |")
        lines.extend(
            [
                "",
                "## 2. Endpoint Results & p50/p95 Latency",
                "",
                "| ID | Method & Path | Expected | Actual | p50 (ms) | p95 (ms) | Budget (ms) | Status | Notes |",
                "| :--- | :--- | :--- | :--- | ---: | ---: | ---: | :--- | :--- |",
            ]
        )
        for r in results:
            notes = "; ".join(r["issues"] + r["warnings"]) or "OK"
            lines.append(
                f"| `{r['id']}` | `{r['method']} {r['path']}` | `{r['expectedStatusCodes']}` | "
                f"`{r['actualStatusCode']}` | {r['p50Ms']:.2f} | {r['p95Ms']:.2f} | {r['p95BudgetMs']} | **{r['status']}** | {notes} |"
            )
        lines.extend(
            [
                "",
                "## 3. CORS & Security Header Matrix",
                "",
                "| Case | Endpoint | Content-Type | Access-Control-Allow-Origin | X-Content-Type-Options |",
                "| :--- | :--- | :--- | :--- | :--- |",
            ]
        )
        for hm in header_matrix:
            lines.append(
                f"| `{hm['id']}` | `{hm['endpoint']}` | `{hm['contentType']}` | `{hm['allowOrigin']}` | `{hm['nosniff']}` |"
            )
        lines.extend(
            [
                "",
                "## 4. Live Backend Re-Run Command (For Charan / Satya)",
                "",
                "```powershell",
                "python -B scripts/verify_r8_live_integration.py --base-url http://localhost:5000",
                "```",
            ]
        )
        if bug_drafts:
            lines.extend(["", "## 5. Auto-Generated Bug Drafts", ""])
            lines.extend(bug_drafts)
        REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")

    return metrics


def main():
    parser = argparse.ArgumentParser(description="VidyaSetu Round 8 Upgraded HTTP Integration Runner")
    parser.add_argument("--mode", choices=["loopback", "live"], default="loopback")
    parser.add_argument("--base-url", default=None, help="Live backend URL (e.g. http://localhost:5000)")
    parser.add_argument("--timeout", type=float, default=3.0)
    args = parser.parse_args()

    mode = "live" if args.base_url else args.mode
    metrics = run_integration_suite(mode=mode, base_url=args.base_url, timeout=args.timeout, write_outputs=True)
    b = metrics["concurrentBurst"]
    print(
        f"[{metrics['overallStatus']}] R8 HTTP integration ({metrics['mode']}): "
        f"{metrics['passedChecks']}/{metrics['totalChecks']} passed | "
        f"p50={metrics['latencyMs']['p50']:.2f} ms | p95={metrics['latencyMs']['p95']:.2f} ms | "
        f"burst={b['accepted']}/{b['workers']} mutated ({b['status']}) | "
        f"readiness={metrics['mergeReadiness']}."
    )
    if metrics["bugDrafts"]:
        print(f"Bug drafts written to: {REPORT_PATH.relative_to(ROOT_DIR)}")
    sys.exit(0 if metrics["overallStatus"] == "PASS" else 1)


if __name__ == "__main__":
    main()
