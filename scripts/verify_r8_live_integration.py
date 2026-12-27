"""Round 8 Maximum-Strength Live + Loopback HTTP Integration QA Runner (stdlib only)."""

import argparse
import concurrent.futures
import gzip
import hashlib
import json
import math
import re
import sys
import tempfile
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
SLOW_2G_BPS = 50_000 / 8.0
REGULAR_3G_BPS = 400_000 / 8.0


def _percentile(values, pct):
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
    issues = []
    if not isinstance(payload, dict):
        return ["Response root is not a JSON object."]
    for key in required_keys or []:
        if key not in payload:
            issues.append(f"Missing required key '{key}'.")
    for key, exp_type in (expected_types or {}).items():
        if key in payload and not _matches_type(payload[key], exp_type):
            issues.append(f"Field '{key}' expected {exp_type}, got {type(payload[key]).__name__}.")
    return issues


def compute_contract_fingerprint(contract_shapes):
    canonical = json.dumps(sorted(contract_shapes, key=lambda x: x["id"]), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _event_digest(ev):
    canon = {
        "lesson_id": ev.get("lesson_id"),
        "status": ev.get("status"),
        "score": ev.get("score"),
        "max_score": ev.get("max_score"),
        "note": ev.get("note", ""),
    }
    return hashlib.sha256(json.dumps(canon, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def compare_to_loopback(live_metrics, baseline_metrics):
    """Compare live backend metrics against loopback baseline for drift."""
    diffs = []
    if live_metrics.get("contractFingerprintSha256") != baseline_metrics.get("contractFingerprintSha256"):
        diffs.append("Contract SHA-256 fingerprint differs from loopback baseline.")
    base_by_id = {r["id"]: r for r in baseline_metrics.get("results", [])}
    for r in live_metrics.get("results", []):
        b = base_by_id.get(r["id"])
        if not b:
            continue
        if r["actualStatusCode"] != b["actualStatusCode"]:
            diffs.append(f"{r['id']}: status live={r['actualStatusCode']} vs loopback={b['actualStatusCode']}.")
        if r.get("p95Ms", 0) > max(b.get("p95Ms", 0) * 5, b.get("p95BudgetMs", 500)):
            diffs.append(f"{r['id']}: p95 latency live={r['p95Ms']:.1f}ms vs budget={b.get('p95BudgetMs')}ms.")
    return {
        "status": "MATCH" if not diffs else "DRIFT",
        "fingerprintMatch": live_metrics.get("contractFingerprintSha256") == baseline_metrics.get("contractFingerprintSha256"),
        "diffCount": len(diffs),
        "diffs": diffs,
    }


def _has_telugu_unicode(obj):
    return bool(TELUGU_RE.search(json.dumps(obj, ensure_ascii=False)))


def _format_bug_draft(case_id, name, endpoint, status, details):
    return (
        f"### Bug Draft: [{case_id}] {name}\n"
        f"- **Severity:** `P0 - Blocker`\n"
        f"- **Module:** Live HTTP Integration (`{endpoint}`)\n"
        f"- **Actual Result:** HTTP `{status}` — {details}\n"
        f"- **Expected Result:** Contract status, UTF-8 JSON schema, tenant isolation, tamper guard, and idempotency pass.\n"
        f"- **Network State:** Live/Loopback TCP HTTP check via `scripts/verify_r8_live_integration.py`.\n"
    )


def _create_reference_server(lessons, quizzes, state_file=None, note_max_chars=10000):
    """Thread-safe ephemeral loopback ThreadingHTTPServer with tenant isolation, ETag, gzip, and tamper guard."""
    lessons_by_id = {item["lessonId"]: item for item in lessons}
    valid_lesson_ids = set(lessons_by_id.keys())
    topics_by_lesson = {item["lessonId"]: item["topic"] for item in lessons}
    lessons_raw = json.dumps({"count": len(lessons), "lessons": lessons}, ensure_ascii=False).encode("utf-8")
    lessons_etag = f'"{hashlib.sha256(lessons_raw).hexdigest()[:16]}"'

    state_lock = threading.Lock()
    fault_counters = {}

    if state_file and Path(state_file).exists():
        tenants = json.loads(Path(state_file).read_text(encoding="utf-8"))
    else:
        tenants = {}

    def _get_tenant_locked(student_id):
        if student_id not in tenants:
            tenants[student_id] = {
                "seen_digests": {},
                "completed_lessons": [],
                "quiz_attempts": {},
                "saved_notes": {},
            }
        return tenants[student_id]

    def _persist_locked():
        if state_file:
            Path(state_file).write_text(json.dumps(tenants, ensure_ascii=False, indent=2), encoding="utf-8")

    class ReferenceHandler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):  # noqa: A002
            return

        def _student_id(self):
            return (self.headers.get("X-Student-Id") or "default_student").strip() or "default_student"

        def _send_bytes(self, status_code, raw, content_type="application/json; charset=utf-8", extra_headers=None):
            accept_enc = (self.headers.get("Accept-Encoding") or "").lower()
            send_raw = raw
            hdrs = dict(extra_headers or {})
            if raw and "gzip" in accept_enc and status_code == 200:
                send_raw = gzip.compress(raw)
                hdrs["Content-Encoding"] = "gzip"
            self.send_response(status_code)
            if status_code != 304:
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(send_raw)))
            self.send_header("X-Content-Type-Options", "nosniff")
            origin = self.headers.get("Origin")
            self.send_header("Access-Control-Allow-Origin", origin if origin else "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Student-Id, X-QA-Fault-Mode, If-None-Match")
            for k, v in hdrs.items():
                self.send_header(k, v)
            self.end_headers()
            if status_code != 304 and send_raw:
                self.wfile.write(send_raw)

        def _send_json(self, status_code, payload, extra_headers=None):
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self._send_bytes(status_code, raw, extra_headers=extra_headers)

        def _read_json_body(self):
            length = int(self.headers.get("Content-Length", "0") or 0)
            raw = self.rfile.read(length) if length > 0 else b""
            if not raw:
                return None, "Empty request body."
            try:
                return json.loads(raw.decode("utf-8")), None
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                return None, f"Malformed JSON: {exc}"

        def _validate_and_apply_event(self, student_id, ev):
            if not isinstance(ev, dict):
                return "rejected", 400, "ERR_NOT_OBJECT: event must be JSON object"
            event_id = ev.get("event_id")
            lesson_id = ev.get("lesson_id")
            if not isinstance(event_id, str) or not event_id.strip():
                return "rejected", 400, "ERR_MISSING_EVENT_ID: event_id required"
            if not isinstance(lesson_id, str) or lesson_id not in valid_lesson_ids:
                return "rejected", 400, f"ERR_UNKNOWN_LESSON: invalid lesson_id '{lesson_id}'"
            ts = ev.get("timestamp_utc")
            if ts is not None and (not isinstance(ts, str) or not ISO_UTC_RE.match(ts)):
                return "rejected", 400, f"ERR_BAD_TIMESTAMP: invalid UTC timestamp '{ts}'"
            note = ev.get("note")
            if note is not None and isinstance(note, str) and len(note) > note_max_chars:
                return "rejected", 413, f"ERR_OVERSIZED_NOTE: note length {len(note)} exceeds {note_max_chars}"
            score = ev.get("score")
            max_score = ev.get("max_score")
            if score is not None or max_score is not None:
                if not _matches_type(score, "int") or not _matches_type(max_score, "int"):
                    return "rejected", 400, "ERR_INVALID_SCORE_TYPE: score/max_score must be int"
                if max_score <= 0 or score < 0 or score > max_score:
                    return "rejected", 400, "ERR_SCORE_RANGE: score must be within [0, max_score]"

            digest = _event_digest(ev)
            with state_lock:
                t = _get_tenant_locked(student_id)
                prev_digest = t["seen_digests"].get(event_id)
                if prev_digest is not None:
                    if prev_digest == digest:
                        return "deduplicated", 200, None
                    return "conflict", 409, f"ERR_IDEMPOTENCY_CONFLICT: event_id '{event_id}' replayed with tampered payload"
                t["seen_digests"][event_id] = digest
                if ev.get("status") == "completed" and lesson_id not in t["completed_lessons"]:
                    t["completed_lessons"].append(lesson_id)
                if isinstance(note, str) and note:
                    t["saved_notes"][lesson_id] = note
                if score is not None and max_score is not None:
                    prev = t["quiz_attempts"].get(lesson_id, [0, max_score])
                    t["quiz_attempts"][lesson_id] = [score, max_score] if score >= prev[0] else prev
                _persist_locked()
                return "accepted", 201, None

        def do_OPTIONS(self):  # noqa: N802
            self._send_json(200, {"ok": True})

        def do_DELETE(self):  # noqa: N802
            self._send_json(405, {"error": "Method DELETE is not allowed on this endpoint."})

        def do_GET(self):  # noqa: N802
            path = self.path.split("?", 1)[0]
            if self.headers.get("X-QA-Fault-Mode") == "slow":
                time.sleep(0.5)
                try:
                    self._send_json(200, {"status": "slow_ok"})
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
                    pass
                return
            if path == "/api/lessons":
                inm = (self.headers.get("If-None-Match") or "").strip()
                if inm == lessons_etag:
                    self._send_bytes(304, b"", extra_headers={"ETag": lessons_etag})
                    return
                self._send_bytes(200, lessons_raw, extra_headers={"ETag": lessons_etag})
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
                sid = self._student_id()
                with state_lock:
                    t = _get_tenant_locked(sid)
                    done_count = len(t["completed_lessons"])
                    pct = round(min(100.0, max(0.0, (done_count / max(len(lessons), 1)) * 100.0)), 2)
                    qa_map = t["quiz_attempts"]
                    if qa_map:
                        total_s = sum(pair[0] for pair in qa_map.values())
                        total_m = sum(pair[1] for pair in qa_map.values())
                        acc = round((total_s / max(total_m, 1)) * 100.0, 2)
                        weak = [topics_by_lesson.get(lid, lid) for lid, (sc, ms) in qa_map.items() if (sc / max(ms, 1)) * 100.0 < 70.0]
                    else:
                        acc, weak = 0.0, []
                    notes_snapshot = dict(t["saved_notes"])
                self._send_json(
                    200,
                    {
                        "completed_count": done_count,
                        "completion_percent": pct,
                        "quiz_accuracy_percent": acc,
                        "weak_topics": weak,
                        "saved_notes": notes_snapshot,
                    },
                )
                return
            self._send_json(404, {"error": f"Unknown endpoint '{path}'."})

        def do_POST(self):  # noqa: N802
            path = self.path.split("?", 1)[0]
            sid = self._student_id()
            if self.headers.get("X-QA-Fault-Mode") == "429-503" and path == "/api/sync":
                with state_lock:
                    count = fault_counters.get("429-503", 0) + 1
                    fault_counters["429-503"] = count
                if count in (1, 2):
                    # Drain request body only on early 429/503 returns so Windows TCP does not send RST.
                    drain_len = int(self.headers.get("Content-Length", "0") or 0)
                    if drain_len > 0:
                        self.rfile.read(drain_len)
                if count == 1:
                    self._send_json(429, {"error": "Rate limit exceeded (simulated QA)."}, {"Retry-After": "0.02"})
                    return
                if count == 2:
                    self._send_json(503, {"error": "Service temporarily unavailable (simulated QA)."})
                    return

            body, err = self._read_json_body()
            if err:
                self._send_json(400, {"error": err})
                return
            if path == "/api/progress":
                outcome, code, reason = self._validate_and_apply_event(sid, body)
                if outcome in ("rejected", "conflict"):
                    self._send_json(code, {"error": reason})
                    return
                resp = {"status": outcome, "event_id": body["event_id"]}
                if "note" in body:
                    resp["note"] = body["note"]
                self._send_json(code, resp)
                return
            if path == "/api/sync":
                events = body.get("events") if isinstance(body, dict) else None
                if not isinstance(events, list):
                    self._send_json(400, {"error": "Field 'events' must be a JSON array."})
                    return
                accepted = deduplicated = rejected = conflicts = 0
                errors = []
                for ev in events:
                    outcome, _, reason = self._validate_and_apply_event(sid, ev)
                    if outcome == "accepted":
                        accepted += 1
                    elif outcome == "deduplicated":
                        deduplicated += 1
                    elif outcome == "conflict":
                        conflicts += 1
                        errors.append(reason)
                    else:
                        rejected += 1
                        errors.append(reason)
                status_out = 409 if conflicts > 0 and accepted == 0 else 200
                self._send_json(
                    status_out,
                    {"accepted": accepted, "deduplicated": deduplicated, "rejected": rejected, "conflicts": conflicts, "errors": errors},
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
                    summary = lesson.get("summary", "కిరణజన్య సంయోగక్రియలో మొక్కలు ఆక్సిజన్ విడుదల చేస్తాయి.") if lesson else "కిరణజన్య సంయోగక్రియలో మొక్కలు ఆక్సిజన్ విడుదల చేస్తాయి."
                    answer = f"[ఆఫ్‌లైన్ ఫాల్‌బ్యాక్] {summary}"
                else:
                    summary = lesson.get("summary", "Use inverse operations on both sides to isolate the variable x.") if lesson else "Use inverse operations on both sides to isolate the variable x."
                    answer = f"[Offline Fallback] {summary}"
                self._send_json(200, {"mode": "offline_fallback", "answer": answer})
                return
            self._send_json(404, {"error": f"Unknown endpoint '{path}'."})

    server = ThreadingHTTPServer(("127.0.0.1", 0), ReferenceHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread, f"http://127.0.0.1:{port}"


def _http_request(url, method, body_bytes=None, origin=None, extra_headers=None, timeout=3.0):
    headers = {"Accept": "application/json"}
    if origin:
        headers["Origin"] = origin
    if body_bytes is not None:
        headers["Content-Type"] = "application/json; charset=utf-8"
    if extra_headers:
        headers.update(extra_headers)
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


def _run_tenant_isolation(target_base, cfg, origin, timeout):
    body_a = json.dumps(
        {"event_id": cfg["event_id"], "lesson_id": cfg["lesson_id"], "status": "completed", "note": cfg["note"], "timestamp_utc": cfg["timestamp_utc"]},
        ensure_ascii=False,
    ).encode("utf-8")
    st_a, _, _, _, err_a = _http_request(f"{target_base}/api/progress", "POST", body_bytes=body_a, origin=origin, extra_headers={"X-Student-Id": cfg["studentA"]}, timeout=timeout)
    st_b, _, raw_b, _, err_b = _http_request(f"{target_base}/api/insights", "GET", origin=origin, extra_headers={"X-Student-Id": cfg["studentB"]}, timeout=timeout)
    b_payload = json.loads(raw_b.decode("utf-8")) if (not err_b and st_b == 200) else {}
    leaked = cfg["note"] in json.dumps(b_payload, ensure_ascii=False) or b_payload.get("completed_count", 0) > 0
    passed = (not err_a and not err_b and st_a in (200, 201) and st_b == 200 and not leaked)
    return {"status": "PASS" if passed else "FAIL", "studentACreated": st_a in (200, 201), "studentBCount": b_payload.get("completed_count", -1), "leaked": leaked}


def _run_tampered_replay(target_base, cfg, origin, timeout):
    orig = json.dumps(
        {
            "events": [
                {"event_id": cfg["event_id"], "lesson_id": cfg["lesson_id"], "status": "completed", "score": cfg["original_score"], "max_score": cfg["max_score"], "note": cfg["original_note"], "timestamp_utc": cfg["timestamp_utc"]}
            ]
        },
        ensure_ascii=False,
    ).encode("utf-8")
    tampered = json.dumps(
        {
            "events": [
                {"event_id": cfg["event_id"], "lesson_id": cfg["lesson_id"], "status": "completed", "score": cfg["tampered_score"], "max_score": cfg["max_score"], "note": cfg["tampered_note"], "timestamp_utc": cfg["timestamp_utc"]}
            ]
        },
        ensure_ascii=False,
    ).encode("utf-8")
    hdr = {"X-Student-Id": "student_tamper_qa"}
    st1, _, _, _, _ = _http_request(f"{target_base}/api/sync", "POST", body_bytes=orig, origin=origin, extra_headers=hdr, timeout=timeout)
    st2, _, raw2, _, _ = _http_request(f"{target_base}/api/sync", "POST", body_bytes=orig, origin=origin, extra_headers=hdr, timeout=timeout)
    st3, _, _, _, _ = _http_request(f"{target_base}/api/sync", "POST", body_bytes=tampered, origin=origin, extra_headers=hdr, timeout=timeout)
    dedup_ok = st2 == 200 and json.loads(raw2.decode("utf-8")).get("deduplicated", 0) == 1
    conflict_ok = st3 in (400, 409)
    return {"status": "PASS" if (st1 == 200 and dedup_ok and conflict_ok) else "FAIL", "initialStatus": st1, "identicalReplayStatus": st2, "tamperedStatus": st3}


def _run_etag_gzip_check(target_base, cfg, origin, timeout):
    url = f"{target_base}{cfg['path']}"
    st1, h1, raw1, _, err1 = _http_request(url, "GET", origin=origin, extra_headers={"Accept-Encoding": "gzip"}, timeout=timeout)
    if err1 or st1 != 200:
        return {"status": "FAIL", "error": err1 or f"status={st1}"}
    enc = _header_get_ci(h1, "Content-Encoding").lower()
    etag = _header_get_ci(h1, "ETag")
    gzip_valid = False
    raw_len = len(raw1)
    if enc == "gzip":
        decompressed = gzip.decompress(raw1)
        gzip_valid = len(decompressed) > 0
        raw_len = len(decompressed)
    st_304 = 0
    if etag:
        st_304, _, _, _, _ = _http_request(url, "GET", origin=origin, extra_headers={"If-None-Match": etag}, timeout=timeout)
    passed = gzip_valid and st_304 == 304
    return {
        "status": "PASS" if passed else ("WARN" if st1 == 200 else "FAIL"),
        "gzipEncoded": gzip_valid,
        "etag": etag,
        "conditionalStatus": st_304,
        "wireBytesGzip": len(raw1),
        "rawBytes": raw_len,
        "savedBytes": max(0, raw_len - len(raw1)),
    }


def _run_timeout_check(target_base, cfg, origin):
    url = f"{target_base}{cfg['path']}"
    _, _, _, elapsed_ms, err = _http_request(
        url, "GET", origin=origin, extra_headers={"X-QA-Fault-Mode": "slow"}, timeout=float(cfg.get("clientTimeoutSec", 0.15))
    )
    timed_out_cleanly = bool(err) and ("timed out" in err.lower() or "timeout" in err.lower())
    return {"status": "PASS" if timed_out_cleanly else "FAIL", "elapsedMs": round(elapsed_ms, 2), "error": err or "did not time out"}


def _run_retry_recovery(target_base, retry_cfg, origin, timeout):
    max_retries = int(retry_cfg.get("maxRetries", 4))
    cap_s = float(retry_cfg.get("backoffCapSeconds", 2.0))
    body_bytes = json.dumps(
        {"events": [{"event_id": retry_cfg["event_id"], "lesson_id": retry_cfg["lesson_id"], "event_type": "lesson_status", "status": retry_cfg["status"], "note": retry_cfg["note"], "timestamp_utc": retry_cfg["timestamp_utc"]}]},
        ensure_ascii=False,
    ).encode("utf-8")
    url = f"{target_base}{retry_cfg['endpoint']}"
    statuses, delays, accepted = [], [], 0
    for attempt in range(max_retries):
        code, hdrs, raw, _, err = _http_request(url, "POST", body_bytes=body_bytes, origin=origin, extra_headers={"X-QA-Fault-Mode": "429-503"}, timeout=timeout)
        statuses.append(code)
        if err:
            return {"status": "FAIL", "statuses": statuses, "delaysSec": delays, "error": err}
        if code in (429, 503):
            ra = _header_get_ci(hdrs, "Retry-After")
            wait_s = min(cap_s, float(ra) if ra else 0.02 * (2 ** attempt))
            delays.append(round(wait_s, 3))
            time.sleep(wait_s)
            continue
        if code == 200:
            accepted = json.loads(raw.decode("utf-8")).get("accepted", 0)
            break
    passed = statuses[:3] == [429, 503, 200] and accepted == 1
    return {"status": "PASS" if passed else "FAIL", "attempts": len(statuses), "statuses": statuses, "delaysSec": delays, "accepted": accepted}


def _run_restart_durability(lessons, quizzes, cfg, origin, timeout):
    with tempfile.TemporaryDirectory() as tmpdir:
        state_file = Path(tmpdir) / "r8_state.json"
        s1, t1, url1 = _create_reference_server(lessons, quizzes, state_file=state_file)
        try:
            body = json.dumps(
                {"event_id": cfg["event_id"], "lesson_id": cfg["lesson_id"], "status": cfg["status"], "score": cfg["score"], "max_score": cfg["max_score"], "note": cfg["note"], "timestamp_utc": cfg["timestamp_utc"]},
                ensure_ascii=False,
            ).encode("utf-8")
            st_write, _, _, _, err_w = _http_request(f"{url1}/api/progress", "POST", body_bytes=body, origin=origin, timeout=timeout)
        finally:
            s1.shutdown()
            s1.server_close()
            t1.join(timeout=2.0)

        s2, t2, url2 = _create_reference_server(lessons, quizzes, state_file=state_file)
        try:
            st_read, _, raw_read, _, err_r = _http_request(f"{url2}/api/insights", "GET", origin=origin, timeout=timeout)
            payload = json.loads(raw_read.decode("utf-8")) if (not err_r and st_read == 200) else {}
        finally:
            s2.shutdown()
            s2.server_close()
            t2.join(timeout=2.0)

    survived_count = payload.get("completed_count") == 1
    survived_acc = payload.get("quiz_accuracy_percent") == 100.0
    survived_note = payload.get("saved_notes", {}).get(cfg["lesson_id"]) == cfg["note"]
    passed = not err_w and not err_r and st_write in (200, 201) and st_read == 200 and survived_count and survived_acc and survived_note
    return {"status": "PASS" if passed else "FAIL", "completedSurvived": survived_count, "quizAccuracySurvived": survived_acc, "teluguNoteSurvived": survived_note}


def _run_concurrent_burst(target_base, burst_cfg, origin, timeout):
    workers = int(burst_cfg.get("workers", 16))
    body_bytes = json.dumps(
        {"events": [{"event_id": burst_cfg["event_id"], "lesson_id": burst_cfg["lesson_id"], "event_type": "lesson_status", "status": burst_cfg["status"], "note": burst_cfg["note"], "timestamp_utc": burst_cfg["timestamp_utc"]}]},
        ensure_ascii=False,
    ).encode("utf-8")
    url = f"{target_base}/api/sync"

    def _worker(_idx):
        return _http_request(url, "POST", body_bytes=body_bytes, origin=origin, extra_headers={"X-Student-Id": "student_burst_qa"}, timeout=timeout)

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        outcomes = list(pool.map(_worker, range(workers)))

    total_accepted = total_dedup = server_errors = net_errors = 0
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

    passed = net_errors == 0 and server_errors == 0 and total_accepted == burst_cfg.get("expected_accepted", 1) and total_dedup == burst_cfg.get("expected_deduplicated", workers - 1)
    return {"workers": workers, "accepted": total_accepted, "deduplicated": total_dedup, "serverErrors": server_errors, "networkErrors": net_errors, "p50Ms": _percentile(latencies, 50), "p95Ms": _percentile(latencies, 95), "status": "PASS" if passed else "FAIL"}


def run_integration_suite(mode="loopback", base_url=None, timeout=3.0, write_outputs=True, compare_loopback=False):
    matrix = json.loads(MATRIX_PATH.read_text(encoding="utf-8"))
    lessons = json.loads(LESSONS_PATH.read_text(encoding="utf-8"))["lessons"]
    quizzes = json.loads(QUIZZES_PATH.read_text(encoding="utf-8"))["questions"]
    note_max_chars = int(matrix.get("noteMaxChars", 10000))

    effective_mode = "live" if base_url else mode
    server = thread = tmpdir_obj = None
    target_base = base_url.rstrip("/") if base_url else None
    if effective_mode == "loopback":
        tmpdir_obj = tempfile.TemporaryDirectory()
        server, thread, target_base = _create_reference_server(lessons, quizzes, state_file=Path(tmpdir_obj.name) / "suite_state.json", note_max_chars=note_max_chars)

    origin = f"http://{matrix.get('corsTestOrigin', 'localhost:5173')}"
    results, bug_drafts, schema_drift_findings, header_matrix, contract_shapes, all_latencies = [], [], [], [], [], []
    utf8_ok_all = cors_ok_all = nosniff_ok_all = idempotency_ok = True

    try:
        for case in matrix["cases"]:
            url = f"{target_base}{case['path']}"
            if "raw_body" in case:
                body_bytes = case["raw_body"].encode("utf-8")
            elif case.get("oversized_note_chars"):
                req_obj = dict(case["request_body"])
                req_obj["note"] = "A" * int(case["oversized_note_chars"])
                body_bytes = json.dumps(req_obj, ensure_ascii=False).encode("utf-8")
            elif case.get("request_body") is not None:
                body_bytes = json.dumps(case["request_body"], ensure_ascii=False).encode("utf-8")
            else:
                body_bytes = None

            status_code, headers, raw, latency_ms, net_err = _http_request(url, case["method"], body_bytes=body_bytes, origin=origin, timeout=timeout)
            raw_bytes = len(raw)
            gz_bytes = len(gzip.compress(raw)) if raw else 0
            s2g_sec = round(gz_bytes / SLOW_2G_BPS, 3) if gz_bytes else 0.0
            s3g_sec = round(gz_bytes / REGULAR_3G_BPS, 3) if gz_bytes else 0.0

            case_latencies = [latency_ms]
            issues, warnings, payload = [], [], None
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
                    payload = json.loads(raw.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                    issues.append(f"Response is not valid UTF-8 JSON: {exc}")

                if payload is not None:
                    drift = detect_schema_drift(payload, case.get("required_response_keys"), case.get("expected_types"))
                    if drift:
                        issues.extend(drift)
                        schema_drift_findings.append({"case_id": case["id"], "issues": drift})
                    contract_shapes.append(
                        {"id": case["id"], "statusCodes": case["expected_status_codes"], "keys": sorted(payload.keys()) if isinstance(payload, dict) else [], "types": {k: type(v).__name__ for k, v in sorted(payload.items())} if isinstance(payload, dict) else {}}
                    )
                    if case.get("check_telugu_unicode") and not _has_telugu_unicode(payload):
                        utf8_ok_all = False
                        issues.append("Expected Telugu Unicode (U+0C00-U+0C7F) missing in response.")
                    if case.get("check_bilingual_parity") and isinstance(payload.get("lessons"), list):
                        en_cnt = sum(1 for item in payload["lessons"] if item.get("languageCode") == "en")
                        te_cnt = sum(1 for item in payload["lessons"] if item.get("languageCode") == "te")
                        if en_cnt != te_cnt or en_cnt == 0:
                            issues.append(f"Bilingual parity mismatch: en={en_cnt}, te={te_cnt}.")
                    if case.get("check_insights_bounds"):
                        cp, qa = payload.get("completion_percent", -1), payload.get("quiz_accuracy_percent", -1)
                        if not (0 <= cp <= 100) or not (0 <= qa <= 100):
                            issues.append(f"Insights out of [0,100]: completion={cp}, accuracy={qa}.")
                    if case.get("check_xss_safe_json") and ("text/html" in content_type or "<script>" not in payload.get("note", "")):
                        issues.append("XSS safety check failed: note must return safely encoded inside JSON.")
                    if case.get("check_assistant_mode") and payload.get("mode", "") not in ALLOWED_ASSISTANT_MODES:
                        warnings.append(f"Unexpected assistant mode '{payload.get('mode', '')}'.")
                    replay_count = int(case.get("replay_count", 1))
                    if case.get("check_idempotency_replay") and replay_count > 1:
                        for _ in range(replay_count - 1):
                            st_r, _, raw_r, lat_r, err_r = _http_request(url, case["method"], body_bytes=body_bytes, origin=origin, timeout=timeout)
                            case_latencies.append(lat_r)
                            if err_r or st_r != 200:
                                idempotency_ok = False
                                issues.append(f"Replay call failed: status={st_r}, err={err_r}")
                            else:
                                pr = json.loads(raw_r.decode("utf-8"))
                                if pr.get("accepted", 1) != 0 or pr.get("deduplicated", 0) < 1:
                                    idempotency_ok = False
                                    issues.append(f"Replay not idempotent: accepted={pr.get('accepted')}, deduplicated={pr.get('deduplicated')}.")

            p50_ms, p95_ms = _percentile(case_latencies, 50), _percentile(case_latencies, 95)
            all_latencies.extend(case_latencies)
            p95_budget = case.get("p95_budget_ms", case["max_latency_ms"])
            if p95_ms > p95_budget:
                warnings.append(f"p95 latency {p95_ms:.1f} ms exceeded budget {p95_budget} ms.")
            if (gz_bytes / 1024.0) > float(case.get("max_gzip_kb", 50.0)):
                warnings.append(f"Gzipped wire size {gz_bytes / 1024.0:.2f} KB exceeded budget.")

            outcome = "FAIL" if issues else ("WARN" if warnings else "PASS")
            if issues:
                bug_drafts.append(_format_bug_draft(case["id"], case["name"], f"{case['method']} {case['path']}", status_code, "; ".join(issues)))
            header_matrix.append({"id": case["id"], "endpoint": f"{case['method']} {case['path']}", "contentType": content_type or "-", "allowOrigin": acao or "-", "nosniff": nosniff or "-"})
            results.append(
                {
                    "id": case["id"], "name": case["name"], "category": case["category"], "method": case["method"], "path": case["path"],
                    "expectedStatusCodes": case["expected_status_codes"], "actualStatusCode": status_code, "latencyMs": round(max(case_latencies), 2),
                    "p50Ms": p50_ms, "p95Ms": p95_ms, "thresholdMs": case["max_latency_ms"], "p95BudgetMs": p95_budget,
                    "rawBytes": raw_bytes, "gzipBytes": gz_bytes, "slow2gSec": s2g_sec, "regular3gSec": s3g_sec,
                    "status": outcome, "issues": issues, "warnings": warnings, "description": case["description"],
                }
            )

        burst_result = _run_concurrent_burst(target_base, matrix["concurrentBurst"], origin, timeout)
        tenant_result = _run_tenant_isolation(target_base, matrix["tenantIsolation"], origin, timeout)
        tamper_result = _run_tampered_replay(target_base, matrix["tamperedReplay"], origin, timeout)
        etag_result = _run_etag_gzip_check(target_base, matrix["etagGzipCheck"], origin, timeout)
        if effective_mode == "loopback":
            retry_result = _run_retry_recovery(target_base, matrix["retryRecovery"], origin, timeout)
            timeout_result = _run_timeout_check(target_base, matrix["timeoutCheck"], origin)
            restart_result = _run_restart_durability(lessons, quizzes, matrix["restartDurability"], origin, timeout)
        else:
            retry_result = {"status": "SKIPPED", "reason": "Loopback fault header not active on live backend."}
            timeout_result = {"status": "SKIPPED", "reason": "Loopback slow header not active on live backend."}
            restart_result = {"status": "SKIPPED", "reason": "Restart durability runs in loopback mode only."}
    finally:
        if server is not None:
            server.shutdown()
            server.server_close()
        if thread is not None:
            thread.join(timeout=2.0)
        if tmpdir_obj is not None:
            tmpdir_obj.cleanup()

    by_id = {r["id"]: r["status"] for r in results}
    by_id["R8-RESTART"] = restart_result["status"]
    journey_strip = [{"step": js["step"], "label": js["label"], "caseId": js["caseId"], "status": by_id.get(js["caseId"], "SKIPPED")} for js in matrix.get("journeySteps", [])]

    passed = sum(1 for r in results if r["status"] in ("PASS", "WARN"))
    failed = sum(1 for r in results if r["status"] == "FAIL")
    warned = sum(1 for r in results if r["status"] == "WARN")
    overall_ok = (
        failed == 0
        and burst_result["status"] == "PASS"
        and tenant_result["status"] == "PASS"
        and tamper_result["status"] == "PASS"
        and etag_result["status"] in ("PASS", "WARN")
        and retry_result["status"] in ("PASS", "SKIPPED")
        and timeout_result["status"] in ("PASS", "SKIPPED")
        and restart_result["status"] in ("PASS", "SKIPPED")
    )
    fingerprint = compute_contract_fingerprint(contract_shapes)
    backend_exists = (ROOT_DIR / "backend").exists()
    merge_readiness = "Live Verified" if (effective_mode == "live" and overall_ok) else ("Loopback Ready (Pending Backend Merge)" if not backend_exists else "Ready for Live Re-Run")

    metrics = {
        "schemaVersion": "1.3.0",
        "generatedUtc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "mode": effective_mode,
        "targetBaseUrl": target_base if effective_mode == "live" else "loopback://127.0.0.1:<ephemeral>",
        "overallStatus": "PASS" if overall_ok else "FAIL",
        "contractFingerprintSha256": fingerprint,
        "frontendPresent": (ROOT_DIR / "frontend").exists(),
        "backendPresent": backend_exists,
        "mergeReadiness": merge_readiness,
        "totalChecks": len(results),
        "passedChecks": passed,
        "warnedChecks": warned,
        "failedChecks": failed,
        "latencyMs": {"min": round(min(all_latencies), 2) if all_latencies else 0.0, "avg": round(sum(all_latencies) / len(all_latencies), 2) if all_latencies else 0.0, "p50": _percentile(all_latencies, 50), "p95": _percentile(all_latencies, 95), "max": round(max(all_latencies), 2) if all_latencies else 0.0},
        "utf8TeluguOk": utf8_ok_all,
        "corsHeadersOk": cors_ok_all,
        "nosniffHeadersOk": nosniff_ok_all,
        "idempotencyOk": idempotency_ok and tamper_result["status"] == "PASS",
        "concurrentBurst": burst_result,
        "tenantIsolation": tenant_result,
        "tamperedReplay": tamper_result,
        "etagGzipCheck": etag_result,
        "retryRecovery": retry_result,
        "timeoutCheck": timeout_result,
        "restartDurability": restart_result,
        "journeyStrip": journey_strip,
        "headerMatrix": header_matrix,
        "schemaDriftFindings": schema_drift_findings,
        "results": results,
        "bugDrafts": bug_drafts,
        "loopbackComparison": {"status": "BASELINE", "diffCount": 0, "diffs": []},
    }

    if compare_loopback and effective_mode == "live":
        baseline = json.loads(METRICS_PATH.read_text(encoding="utf-8")) if METRICS_PATH.exists() else run_integration_suite(mode="loopback", write_outputs=False)
        metrics["loopbackComparison"] = compare_to_loopback(metrics, baseline)

    if write_outputs:
        METRICS_PATH.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
        lines = [
            "# VidyaSetu – Round 8 Maximum-Strength Live HTTP Integration Report",
            "",
            f"- **Generated (UTC):** `{metrics['generatedUtc']}`",
            f"- **Mode:** `{effective_mode}` (`{metrics['targetBaseUrl']}`)",
            f"- **Overall Status:** `{metrics['overallStatus']}` (`{passed}/{len(results)}` endpoints passed, `{warned}` warned, `{failed}` failed)",
            f"- **Contract SHA-256 Fingerprint:** `{fingerprint}`",
            f"- **Latency (ms):** min `{metrics['latencyMs']['min']}` | p50 `{metrics['latencyMs']['p50']}` | p95 `{metrics['latencyMs']['p95']}` | max `{metrics['latencyMs']['max']}`",
            f"- **16-Thread Burst:** `{burst_result['status']}` (`{burst_result['accepted']}/{burst_result['workers']}` mutated) | **Tenant Isolation:** `{tenant_result['status']}` | **Tamper Guard:** `{tamper_result['status']}`",
            f"- **ETag/Gzip:** `{etag_result['status']}` (`304` saved `{etag_result.get('savedBytes', 0):,}` B) | **Restart Durability:** `{restart_result['status']}` | **429/503 Retry:** `{retry_result['status']}` | **Timeout Safety:** `{timeout_result['status']}`",
            f"- **Merge Readiness:** `{merge_readiness}`",
            "",
            "## 1. Endpoint Results, p50/p95 Latency & Wire Budgets",
            "",
            "| ID | Method & Path | Expected | Actual | p50 / p95 (ms) | Raw / Gzip (B) | 2G / 3G (s) | Status |",
            "| :--- | :--- | :--- | :--- | ---: | ---: | ---: | :--- |",
        ]
        for r in results:
            lines.append(
                f"| `{r['id']}` | `{r['method']} {r['path']}` | `{r['expectedStatusCodes']}` | `{r['actualStatusCode']}` | {r['p50Ms']:.2f} / {r['p95Ms']:.2f} | {r['rawBytes']:,} / {r['gzipBytes']:,} | {r['slow2gSec']:.3f} / {r['regular3gSec']:.3f} | **{r['status']}** |"
            )
        lines.extend(
            [
                "",
                "## 2. Live Backend Re-Run Command (For Charan / Satya)",
                "",
                "```powershell",
                "python -B scripts/verify_r8_live_integration.py --base-url http://localhost:5000 --compare-to-loopback",
                "```",
            ]
        )
        if bug_drafts:
            lines.extend(["", "## 3. Auto-Generated Bug Drafts", ""])
            lines.extend(bug_drafts)
        REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")

    return metrics


def main():
    parser = argparse.ArgumentParser(description="VidyaSetu Round 8 Maximum-Strength HTTP Integration Runner")
    parser.add_argument("--mode", choices=["loopback", "live"], default="loopback")
    parser.add_argument("--base-url", default=None, help="Live backend URL (e.g. http://localhost:5000)")
    parser.add_argument("--compare-to-loopback", action="store_true", help="Compare live backend metrics against loopback baseline")
    parser.add_argument("--timeout", type=float, default=3.0)
    args = parser.parse_args()

    mode = "live" if args.base_url else args.mode
    metrics = run_integration_suite(mode=mode, base_url=args.base_url, timeout=args.timeout, write_outputs=True, compare_loopback=args.compare_to_loopback)
    b = metrics["concurrentBurst"]
    print(
        f"[{metrics['overallStatus']}] R8 HTTP integration ({metrics['mode']}): "
        f"{metrics['passedChecks']}/{metrics['totalChecks']} passed | "
        f"p50={metrics['latencyMs']['p50']:.2f} ms | p95={metrics['latencyMs']['p95']:.2f} ms | "
        f"burst={b['accepted']}/{b['workers']} | tenant={metrics['tenantIsolation']['status']} | "
        f"tamper={metrics['tamperedReplay']['status']} | etag={metrics['etagGzipCheck']['status']} | "
        f"restart={metrics['restartDurability']['status']}."
    )
    sys.exit(0 if metrics["overallStatus"] == "PASS" else 1)


if __name__ == "__main__":
    main()
