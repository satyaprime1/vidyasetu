"""Live-ready API Contract Smoke-Test Runner (Python stdlib only).

Supports:
  --mode dry-run (default): validates every contract against local sample_data mock responses.
  --mode live --base-url <url>: sends real HTTP requests via urllib.request with safe timeouts.
Writes docs/api-smoke-test-results.json and docs/api-smoke-test-report.md.
"""

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SPEC_PATH = ROOT_DIR / "sample_data" / "api_contract_expectations.json"
LESSONS_PATH = ROOT_DIR / "sample_data" / "lessons.json"
RESULTS_JSON_PATH = ROOT_DIR / "docs" / "api-smoke-test-results.json"
REPORT_MD_PATH = ROOT_DIR / "docs" / "api-smoke-test-report.md"

TELUGU_UNICODE_RE = re.compile(r"[\u0C00-\u0C7F]")


def validate_response_contract(status_code, body, expected_codes, required_keys):
    """Validate HTTP status code and required top-level JSON keys."""
    issues = []
    if status_code not in expected_codes:
        issues.append(f"Unexpected status {status_code} (expected {expected_codes}).")
    if not isinstance(body, dict):
        issues.append("Response body must be a JSON object.")
        return False, issues
    for key in required_keys:
        if key not in body:
            issues.append(f"Missing required response key '{key}'.")
    return len(issues) == 0, issues


def validate_request_payload(endpoint, payload):
    """Check simple request invariants (e.g., non-empty prompt or lesson_id)."""
    if not isinstance(payload, dict):
        return True, None
    path = endpoint.get("path", "")
    if path == "/api/progress":
        if not payload.get("lesson_id") or not payload.get("event_id"):
            return False, "Missing lesson_id or event_id."
    if path == "/api/assistant":
        prompt = payload.get("prompt", "")
        if not isinstance(prompt, str) or not prompt.strip():
            return False, "Empty or whitespace-only prompt."
    return True, None


def build_dry_run_mock(endpoint, lessons_by_id):
    """Construct realistic deterministic mock response derived from sample_data/lessons.json."""
    path = endpoint["path"]
    if path == "/api/lessons":
        return 200, {"count": len(lessons_by_id), "lessons": list(lessons_by_id.values())}
    if path.startswith("/api/lessons/"):
        lid = path.rsplit("/", 1)[-1]
        if lid in lessons_by_id:
            return 200, {"lesson": lessons_by_id[lid]}
        return 404, {"error": "Lesson not found", "lesson_id": lid}
    if path == "/api/progress":
        return 201, {"status": "saved", "event_id": endpoint["sample_request"]["event_id"]}
    if path == "/api/sync":
        events = endpoint["sample_request"]["events"]
        seen = set()
        accepted = deduplicated = 0
        for e in events:
            eid = e["event_id"]
            if eid in seen:
                deduplicated += 1
            else:
                seen.add(eid)
                accepted += 1
        return 200, {"accepted": accepted, "deduplicated": deduplicated}
    if path == "/api/insights":
        return 200, {
            "completed_count": 4,
            "completion_percent": 40.0,
            "weak_topics": ["Linear Equations"],
        }
    if path == "/api/assistant":
        return 200, {
            "mode": "offline_fallback",
            "answer": "ఆఫ్‌లైన్ పాఠ్య భాగం: పత్రరంధ్రాలు కార్బన్ డయాక్సైడ్ లోపలికి, ఆక్సిజన్ బయటికి వెళ్లడానికి సహాయపడతాయి.",
        }
    return 404, {"error": "Unknown mock endpoint"}


def send_live_request(base_url, method, path, payload=None, timeout=5.0):
    """Send an HTTP request using urllib.request; never raise unhandled exceptions."""
    url = base_url.rstrip("/") + path
    data = None
    headers = {"Accept": "application/json"}
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json; charset=utf-8"

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
            return resp.status, json.loads(raw), elapsed_ms, None
    except urllib.error.HTTPError as exc:
        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        try:
            body = json.loads(exc.read().decode("utf-8"))
        except Exception:
            body = {"error": str(exc.reason)}
        return exc.code, body, elapsed_ms, None
    except Exception as exc:
        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        return None, None, elapsed_ms, f"{type(exc).__name__}: {exc}"


def run_smoke_tests(mode="dry-run", base_url=None, timeout=5.0):
    """Execute API contract checks in dry-run or live HTTP mode."""
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    lessons_doc = json.loads(LESSONS_PATH.read_text(encoding="utf-8"))
    lessons_by_id = {l["lessonId"]: l for l in lessons_doc["lessons"]}

    results = []
    for ep in spec["endpoints"]:
        method = ep["method"]
        path = ep["path"]
        req_payload = ep.get("sample_request")
        start = time.perf_counter()

        if mode == "dry-run":
            status, body = build_dry_run_mock(ep, lessons_by_id)
            latency_ms = round((time.perf_counter() - start) * 1000, 2)
            net_err = None
        else:
            status, body, latency_ms, net_err = send_live_request(
                base_url, method, path, payload=req_payload, timeout=timeout
            )

        if net_err:
            results.append(
                {
                    "id": ep["id"],
                    "endpoint": f"{method} {path}",
                    "status": "FAIL",
                    "httpStatus": None,
                    "latencyMs": latency_ms,
                    "issues": [f"Network error: {net_err}"],
                }
            )
            continue

        ok, issues = validate_response_contract(
            status, body, ep["expected_status_codes"], ep["required_response_keys"]
        )

        # Verify Telugu Unicode survives in Telugu lesson / assistant mock/live response
        if ok and "TE" in path:
            if not TELUGU_UNICODE_RE.search(json.dumps(body, ensure_ascii=False)):
                ok = False
                issues.append("Telugu Unicode missing from response body.")
        if ok and path == "/api/assistant" and req_payload and req_payload.get("language_code") == "te":
            if not TELUGU_UNICODE_RE.search(json.dumps(body, ensure_ascii=False)):
                ok = False
                issues.append("Telugu Unicode missing from assistant response.")

        results.append(
            {
                "id": ep["id"],
                "endpoint": f"{method} {path}",
                "status": "PASS" if ok else "FAIL",
                "httpStatus": status,
                "latencyMs": latency_ms,
                "issues": issues,
            }
        )

    passed = sum(1 for r in results if r["status"] == "PASS")
    overall_pass = passed == len(results)
    report = {
        "generatedAtUtc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "mode": mode,
        "baseUrl": base_url,
        "overallStatus": "PASS" if overall_pass else "FAIL",
        "totalChecks": len(results),
        "passedChecks": passed,
        "failedChecks": len(results) - passed,
        "results": results,
    }
    RESULTS_JSON_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    rows = "\n".join(
        f"| `{r['id']}` | `{r['endpoint']}` | {r['status']} | {r['httpStatus']} | {r['latencyMs']:.2f} ms | {'; '.join(r['issues']) or 'OK'} |"
        for r in results
    )
    md = f"""# VidyaSetu – API Contract Smoke-Test Report

- **Generated (UTC):** `{report['generatedAtUtc']}`
- **Mode:** `{mode}` {f'(`{base_url}`)' if base_url else '(local fixture mocks)'}
- **Overall Result:** `{report['overallStatus']}` (`{passed}/{len(results)}` endpoints passed)

| ID | Endpoint | Status | HTTP | Latency | Notes |
| :--- | :--- | :--- | :--- | ---: | :--- |
{rows}
"""
    REPORT_MD_PATH.write_text(md, encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description="VidyaSetu API contract smoke-test runner")
    parser.add_argument("--mode", choices=("dry-run", "live"), default="dry-run")
    parser.add_argument("--base-url", default="http://127.0.0.1:5000")
    parser.add_argument("--timeout", type=float, default=5.0)
    args = parser.parse_args()

    if args.mode == "live":
        report = run_smoke_tests(mode="live", base_url=args.base_url, timeout=args.timeout)
    else:
        report = run_smoke_tests(mode="dry-run")

    print(
        f"[{report['overallStatus']}] API smoke tests ({report['mode']}): "
        f"{report['passedChecks']}/{report['totalChecks']} endpoints passed."
    )
    print(f"JSON: {RESULTS_JSON_PATH.relative_to(ROOT_DIR)} | MD: {REPORT_MD_PATH.relative_to(ROOT_DIR)}")
    sys.exit(0 if report["overallStatus"] == "PASS" else 1)


if __name__ == "__main__":
    main()
