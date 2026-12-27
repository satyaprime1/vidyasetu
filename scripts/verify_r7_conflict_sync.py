"""Round 7 Conflict-Safe Sync Certification & Optional Live HTTP Verifier (stdlib only)."""

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
FIXTURES_PATH = ROOT_DIR / "sample_data" / "r7_sync_edge_cases.json"
LESSONS_PATH = ROOT_DIR / "sample_data" / "lessons.json"
QUIZZES_PATH = ROOT_DIR / "sample_data" / "quizzes.json"
METRICS_JSON_PATH = ROOT_DIR / "docs" / "r7-sync-metrics.json"
REPORT_MD_PATH = ROOT_DIR / "docs" / "r7-sync-qa-report.md"

TELUGU_UNICODE_RE = re.compile(r"[\u0C00-\u0C7F]")
STATUS_RANK = {"not_started": 0, "in_progress": 1, "completed": 2}


def load_ref_ids():
    lessons = json.loads(LESSONS_PATH.read_text(encoding="utf-8"))["lessons"]
    quizzes = json.loads(QUIZZES_PATH.read_text(encoding="utf-8"))["questions"]
    return {l["lessonId"] for l in lessons}, {q["questionId"] for q in quizzes}


class R7SyncCertifier:
    """Deterministic idempotent sync verifier supporting multi-device, skew, and dead-letter."""

    def __init__(self, valid_lessons, valid_questions):
        self.valid_lessons = set(valid_lessons)
        self.valid_questions = set(valid_questions)
        self.seen_event_ids = set()
        self.state = {}  # lesson_id -> {status, status_key, note, note_key, best_score}
        self.accepted = 0
        self.deduplicated = 0
        self.rejected = []

    def ingest(self, events):
        for evt in events:
            if not isinstance(evt, dict):
                self.rejected.append({"reason": "ERR_NON_OBJECT", "raw": repr(evt)})
                continue
            eid = evt.get("event_id")
            lid = evt.get("lesson_id")
            status = evt.get("status")
            ts = evt.get("timestamp_utc")
            if not isinstance(eid, str) or not eid.strip():
                self.rejected.append({"reason": "ERR_MISSING_EVENT_ID", "raw": evt})
                continue
            if not isinstance(lid, str) or lid not in self.valid_lessons:
                self.rejected.append({"reason": "ERR_UNKNOWN_LESSON", "event_id": eid, "lesson_id": lid})
                continue
            if status not in STATUS_RANK or not isinstance(ts, str) or not ts.strip():
                self.rejected.append({"reason": "ERR_INVALID_STATUS_OR_TS", "event_id": eid})
                continue
            qid = evt.get("question_id")
            if qid is not None and qid not in self.valid_questions:
                self.rejected.append({"reason": "ERR_UNKNOWN_QUESTION", "event_id": eid, "question_id": qid})
                continue

            if eid in self.seen_event_ids:
                self.deduplicated += 1
                continue

            self.seen_event_ids.add(eid)
            self.accepted += 1
            key = (ts, eid)
            note = evt.get("note")
            has_note = isinstance(note, str) and bool(note.strip())
            score = evt.get("score")

            cur = self.state.get(lid)
            if cur is None:
                self.state[lid] = {
                    "status": status,
                    "status_key": key,
                    "note": note if has_note else None,
                    "note_key": key if has_note else ("", ""),
                    "best_score": score if isinstance(score, int) else 0,
                }
            else:
                if STATUS_RANK[status] > STATUS_RANK[cur["status"]] or (
                    STATUS_RANK[status] == STATUS_RANK[cur["status"]] and key > cur["status_key"]
                ):
                    cur["status"] = status
                    cur["status_key"] = key
                if has_note and key > cur["note_key"]:
                    cur["note"] = note
                    cur["note_key"] = key
                if isinstance(score, int) and score > cur["best_score"]:
                    cur["best_score"] = score


def probe_live_sync(base_url, payload, timeout=4.0):
    """Send a live POST /api/sync request gracefully without raising unhandled tracebacks."""
    url = base_url.rstrip("/") + "/api/sync"
    body = json.dumps({"events": payload}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8", "Accept": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return {"ok": 200 <= resp.status < 300, "httpStatus": resp.status, "error": None}
    except urllib.error.HTTPError as exc:
        return {"ok": False, "httpStatus": exc.code, "error": f"HTTPError {exc.code}: {exc.reason}"}
    except Exception as exc:
        return {"ok": False, "httpStatus": None, "error": f"{type(exc).__name__}: {exc}"}


def run_certification(base_url=None):
    valid_l, valid_q = load_ref_ids()
    fx = json.loads(FIXTURES_PATH.read_text(encoding="utf-8"))
    checks = []

    # 1. 5x Duplicate replay burst
    c1 = R7SyncCertifier(valid_l, valid_q)
    c1.ingest(fx["duplicateReplayBurst"]["events"])
    checks.append(("R7-SYNC-001: 5x duplicate replay", c1.accepted == 1 and c1.deduplicated == 4, f"accepted={c1.accepted}, deduplicated={c1.deduplicated}"))

    # 2. Interrupted mid-batch + overlapping resume vs uninterrupted
    mid = fx["interruptedMidBatch"]
    c_split = R7SyncCertifier(valid_l, valid_q)
    c_split.ingest(mid["events"][: mid["dropAfterIndex"]])
    c_split.ingest(mid["events"][mid["overlapStartIndex"] :])
    c_full = R7SyncCertifier(valid_l, valid_q)
    c_full.ingest(mid["events"])
    checks.append(("R7-SYNC-002: Mid-batch drop + overlap resume", c_split.state == c_full.state and c_split.deduplicated == 1, f"accepted={c_split.accepted}, overlap_dedup={c_split.deduplicated}"))

    # 3. Multi-device conflict & tie-break
    c3 = R7SyncCertifier(valid_l, valid_q)
    c3.ingest(fx["multiDeviceConflict"]["events"])
    ok3 = (
        c3.state["SCI-G8-EN-002"]["status"] == "completed"
        and "Device B" in c3.state["SCI-G8-EN-002"]["note"]
        and "from B" in c3.state["SCI-G8-EN-003"]["note"]
    )
    checks.append(("R7-SYNC-003: Multi-device conflict & tie-break", ok3, f"status={c3.state['SCI-G8-EN-002']['status']}"))

    # 4. Client clock-skew (+/- 15 min)
    c4 = R7SyncCertifier(valid_l, valid_q)
    c4.ingest(fx["clientClockSkew"]["events"])
    ok4 = c4.state["MATH-G8-EN-001"]["status"] == "completed" and c4.state["MATH-G8-EN-001"]["best_score"] == 3
    checks.append(("R7-SYNC-004: +/-15m clock-skew protection", ok4, f"status={c4.state['MATH-G8-EN-001']['status']}, best_score={c4.state['MATH-G8-EN-001']['best_score']}"))

    # 5. Corrupted envelope mixed in valid batch
    c5 = R7SyncCertifier(valid_l, valid_q)
    c5.ingest(fx["corruptedSyncBatch"]["events"])
    checks.append(("R7-SYNC-005: Dead-letter isolation", c5.accepted == 2 and len(c5.rejected) == 3, f"accepted={c5.accepted}, rejected={len(c5.rejected)}"))

    # 6. Bilingual UTF-8 byte-for-byte survival
    c6 = R7SyncCertifier(valid_l, valid_q)
    c6.ingest(fx["bilingualUtf8Integrity"]["events"])
    expected_note = fx["bilingualUtf8Integrity"]["expectedExactNote"]
    actual_note = c6.state["SCI-G8-TE-001"]["note"]
    ok6 = (
        actual_note == expected_note
        and actual_note.encode("utf-8") == expected_note.encode("utf-8")
        and bool(TELUGU_UNICODE_RE.search(actual_note))
        and c6.deduplicated == 1
    )
    checks.append(("R7-SYNC-006: Telugu UTF-8 byte-for-byte", ok6, f"bytes={len(actual_note.encode('utf-8'))}, dedup={c6.deduplicated}"))

    live_result = {"status": "Pending Backend URL", "httpStatus": None, "error": None}
    if base_url:
        probe = probe_live_sync(base_url, fx["duplicateReplayBurst"]["events"][:2])
        live_result = {
            "status": "PASS" if probe["ok"] else "FAIL",
            "httpStatus": probe["httpStatus"],
            "error": probe["error"],
        }

    overall_pass = all(c[1] for c in checks) and (not base_url or live_result["status"] == "PASS")
    metrics = {
        "generatedAtUtc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "overallStatus": "PASS" if overall_pass else "FAIL",
        "fixtureChecksPassed": sum(1 for c in checks if c[1]),
        "fixtureChecksTotal": len(checks),
        "liveSyncStatus": live_result["status"],
        "liveSyncError": live_result["error"],
        "checks": [{"name": n, "status": "PASS" if ok else "FAIL", "detail": d} for n, ok, d in checks],
    }
    METRICS_JSON_PATH.write_text(json.dumps(metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    rows = "\n".join(f"| {n} | **{'PASS' if ok else 'FAIL'}** | `{d}` |" for n, ok, d in checks)
    md = f"""# VidyaSetu – Round 7 Conflict-Safe Sync QA Report

- **Generated (UTC):** `{metrics['generatedAtUtc']}`
- **Overall Status:** `{metrics['overallStatus']}` (`{metrics['fixtureChecksPassed']}/{metrics['fixtureChecksTotal']}` fixture checks passed)
- **Live HTTP `/api/sync` Check:** `{live_result['status']}`{f" ({live_result['error']})" if live_result['error'] else ''}

## 1. Automated Sync Certification Table
| Scenario | Status | Detail |
| :--- | :--- | :--- |
{rows}

## 2. Manual Verification Checklist (When Backend/Frontend Merge)
- **Charan (`POST /api/sync`):** Verify SQLite enforces `UNIQUE(event_id)` on `5x` replay burst and isolates malformed envelopes without failing valid siblings.
- **Nihitha (Offline Queue):** Verify IndexedDB `sync_queue` retains events across mid-batch drop and marks only acknowledged events `synced`.
"""
    REPORT_MD_PATH.write_text(md, encoding="utf-8")
    return metrics


def main():
    parser = argparse.ArgumentParser(description="Round 7 Conflict-Safe Sync Certification")
    parser.add_argument("--base-url", default=None, help="Optional live backend URL to test POST /api/sync")
    args = parser.parse_args()

    m = run_certification(base_url=args.base_url)
    print(
        f"[{m['overallStatus']}] R7 conflict-safe sync: {m['fixtureChecksPassed']}/{m['fixtureChecksTotal']} "
        f"fixture checks passed | live={m['liveSyncStatus']}."
    )
    print(f"JSON: {METRICS_JSON_PATH.relative_to(ROOT_DIR)} | MD: {REPORT_MD_PATH.relative_to(ROOT_DIR)}")
    if m["liveSyncError"]:
        print(f"[INFO] Live probe error: {m['liveSyncError']}")
    sys.exit(0 if m["overallStatus"] == "PASS" else 1)


if __name__ == "__main__":
    main()
