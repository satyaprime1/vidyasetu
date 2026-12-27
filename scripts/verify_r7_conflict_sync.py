"""Round 7 Audit-Grade Conflict-Safe Sync Certification & 20-Seed Convergence Tester (stdlib only)."""

import argparse
import hashlib
import json
import random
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
ISO_UTC_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
STATUS_RANK = {"not_started": 0, "in_progress": 1, "completed": 2}
MAX_NOTE_CHARS = 10000


def load_ref_ids():
    lessons = json.loads(LESSONS_PATH.read_text(encoding="utf-8"))["lessons"]
    quizzes = json.loads(QUIZZES_PATH.read_text(encoding="utf-8"))["questions"]
    return {l["lessonId"] for l in lessons}, {q["questionId"] for q in quizzes}


def materialize_corrupted_batch(raw_events, oversized_len=10500):
    """Expand oversized note markers into actual >10 KB test strings in memory."""
    out = []
    for evt in raw_events:
        if isinstance(evt, dict) and evt.get("note_is_oversized_marker"):
            copy_evt = dict(evt)
            copy_evt["note"] = "A" * oversized_len
            out.append(copy_evt)
        else:
            out.append(evt)
    return out


class R7SyncCertifier:
    """Deterministic idempotent sync verifier with timeline audit & canonical hashing."""

    def __init__(self, valid_lessons, valid_questions):
        self.valid_lessons = set(valid_lessons)
        self.valid_questions = set(valid_questions)
        self.seen_event_ids = set()
        self.state = {}
        self.accepted = 0
        self.deduplicated = 0
        self.conflicts = 0
        self.rejected = []
        self.timeline = []

    def canonical_hash(self):
        canonical = json.dumps(self.state, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]

    def ingest(self, events, scenario_id="UNKNOWN"):
        for evt in events:
            if not isinstance(evt, dict):
                rec = {"scenarioId": scenario_id, "eventId": "<invalid>", "lessonId": "<invalid>", "outcome": "DEAD_LETTER", "rule": "ERR_NON_OBJECT", "detail": "Non-object envelope rejected."}
                self.rejected.append(rec)
                self.timeline.append(rec)
                continue

            eid = evt.get("event_id")
            lid = evt.get("lesson_id")
            status = evt.get("status")
            ts = evt.get("timestamp_utc")
            note = evt.get("note")

            if not isinstance(eid, str) or not eid.strip():
                rec = {"scenarioId": scenario_id, "eventId": "<missing>", "lessonId": str(lid), "outcome": "DEAD_LETTER", "rule": "ERR_MISSING_EVENT_ID", "detail": "Missing or empty event_id."}
                self.rejected.append(rec)
                self.timeline.append(rec)
                continue
            if not isinstance(lid, str) or lid not in self.valid_lessons:
                rec = {"scenarioId": scenario_id, "eventId": eid, "lessonId": str(lid), "outcome": "DEAD_LETTER", "rule": "ERR_UNKNOWN_LESSON", "detail": f"Unknown lesson_id '{lid}'."}
                self.rejected.append(rec)
                self.timeline.append(rec)
                continue
            if status not in STATUS_RANK:
                rec = {"scenarioId": scenario_id, "eventId": eid, "lessonId": lid, "outcome": "DEAD_LETTER", "rule": "ERR_INVALID_STATUS", "detail": f"Invalid status '{status}'."}
                self.rejected.append(rec)
                self.timeline.append(rec)
                continue
            if not isinstance(ts, str) or not ISO_UTC_RE.match(ts):
                rec = {"scenarioId": scenario_id, "eventId": eid, "lessonId": lid, "outcome": "DEAD_LETTER", "rule": "ERR_BAD_TIMESTAMP", "detail": f"Invalid ISO-8601 UTC timestamp '{ts}'."}
                self.rejected.append(rec)
                self.timeline.append(rec)
                continue
            if isinstance(note, str) and len(note) > MAX_NOTE_CHARS:
                rec = {"scenarioId": scenario_id, "eventId": eid, "lessonId": lid, "outcome": "DEAD_LETTER", "rule": "ERR_OVERSIZED_NOTE", "detail": f"Note length {len(note)} exceeds {MAX_NOTE_CHARS} chars."}
                self.rejected.append(rec)
                self.timeline.append(rec)
                continue
            qid = evt.get("question_id")
            if qid is not None and qid not in self.valid_questions:
                rec = {"scenarioId": scenario_id, "eventId": eid, "lessonId": lid, "outcome": "DEAD_LETTER", "rule": "ERR_UNKNOWN_QUESTION", "detail": f"Unknown question_id '{qid}'."}
                self.rejected.append(rec)
                self.timeline.append(rec)
                continue

            if eid in self.seen_event_ids:
                self.deduplicated += 1
                self.timeline.append({"scenarioId": scenario_id, "eventId": eid, "lessonId": lid, "outcome": "DEDUPLICATED", "rule": "IDEMPOTENT_SKIP", "detail": "Duplicate event_id skipped cleanly."})
                continue

            self.seen_event_ids.add(eid)
            self.accepted += 1
            key = (ts, eid)
            has_note = isinstance(note, str) and bool(note.strip())
            score = evt.get("score")
            outcome = "ACCEPTED"
            rule = "STATE_APPLIED"
            detail = f"Applied {status} ({ts})."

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
                if STATUS_RANK[status] < STATUS_RANK[cur["status"]]:
                    outcome = "CONFLICT"
                    rule = "MONOTONIC_STATUS"
                    detail = f"Preserved '{cur['status']}' over incoming '{status}'."
                    self.conflicts += 1
                elif STATUS_RANK[status] > STATUS_RANK[cur["status"]] or (
                    STATUS_RANK[status] == STATUS_RANK[cur["status"]] and key > cur["status_key"]
                ):
                    cur["status"] = status
                    cur["status_key"] = key

                if has_note and key > cur["note_key"]:
                    if cur["note"] is not None and cur["note_key"][0] == ts:
                        outcome = "CONFLICT"
                        rule = "TIE_BREAK_EVENT_ID"
                        detail = f"Timestamp tie at {ts}; '{eid}' won deterministically."
                        self.conflicts += 1
                    cur["note"] = note
                    cur["note_key"] = key

                if isinstance(score, int):
                    if score < cur["best_score"]:
                        outcome = "CONFLICT"
                        rule = "BEST_SCORE_GUARD"
                        detail = f"Preserved best_score={cur['best_score']} over late score={score}."
                        self.conflicts += 1
                    elif score > cur["best_score"]:
                        cur["best_score"] = score

            self.timeline.append({"scenarioId": scenario_id, "eventId": eid, "lessonId": lid, "outcome": outcome, "rule": rule, "detail": detail})


def verify_20_seed_convergence(valid_l, valid_q, events):
    """Shuffle valid events across 20 deterministic seeds and verify identical canonical state hash."""
    hashes = set()
    for seed in range(20):
        shuffled = list(events)
        random.Random(seed).shuffle(shuffled)
        cert = R7SyncCertifier(valid_l, valid_q)
        cert.ingest(shuffled, scenario_id="CONV-20")
        hashes.add(cert.canonical_hash())
    return len(hashes) == 1, 20 if len(hashes) == 1 else 0, sorted(hashes)


def validate_retry_backoff(schedule):
    """Verify exponential backoff progression stays capped and finishes 200 OK."""
    cap = schedule["maxCapSeconds"]
    attempts = schedule["attempts"]
    prev_delay = 0
    for att in attempts[:-1]:
        d = att["backoffSeconds"]
        if d <= prev_delay or d > cap or att["httpStatus"] != 503:
            return False, f"Invalid backoff step {att}"
        prev_delay = d
    final = attempts[-1]
    return final["httpStatus"] == 200 and final["backoffSeconds"] == 0, f"3 attempts, cap={cap}s, final=200 OK"


def probe_live_sync(base_url, payload, timeout=4.0):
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
    full_timeline = []
    dead_letter_all = []

    # 1. 5x replay burst
    c1 = R7SyncCertifier(valid_l, valid_q)
    c1.ingest(fx["duplicateReplayBurst"]["events"], "R7-SYNC-001")
    full_timeline.extend(c1.timeline)
    checks.append(("R7-SYNC-001: 5x duplicate replay", c1.accepted == 1 and c1.deduplicated == 4, f"accepted={c1.accepted}, dedup={c1.deduplicated}"))

    # 2. 8-event interrupted mid-batch + overlap resume
    mid = fx["interruptedMidBatch"]
    c_split = R7SyncCertifier(valid_l, valid_q)
    c_split.ingest(mid["events"][: mid["dropAfterIndex"]], "R7-SYNC-002")
    c_split.ingest(mid["events"][mid["overlapStartIndex"] :], "R7-SYNC-002")
    c_full = R7SyncCertifier(valid_l, valid_q)
    c_full.ingest(mid["events"], "R7-SYNC-002")
    full_timeline.extend(c_split.timeline)
    checks.append(("R7-SYNC-002: 8-event drop + overlap resume", c_split.canonical_hash() == c_full.canonical_hash() and c_split.deduplicated == 2, f"hash={c_split.canonical_hash()}, overlap_dedup={c_split.deduplicated}"))

    # 3. Multi-device conflict & tie-break
    c3 = R7SyncCertifier(valid_l, valid_q)
    c3.ingest(fx["multiDeviceConflict"]["events"], "R7-SYNC-003")
    full_timeline.extend(c3.timeline)
    ok3 = c3.state["SCI-G8-TE-002"]["status"] == "completed" and "డివైస్ B" in c3.state["SCI-G8-TE-002"]["note"] and "from B" in c3.state["SCI-G8-EN-003"]["note"]
    checks.append(("R7-SYNC-003: Multi-device conflict & tie-break", ok3, f"status={c3.state['SCI-G8-TE-002']['status']}, conflicts={c3.conflicts}"))

    # 4. +/-15m clock skew
    c4 = R7SyncCertifier(valid_l, valid_q)
    c4.ingest(fx["clientClockSkew"]["events"], "R7-SYNC-004")
    full_timeline.extend(c4.timeline)
    ok4 = c4.state["MATH-G8-EN-001"]["status"] == "completed" and c4.state["MATH-G8-EN-001"]["best_score"] == 3
    checks.append(("R7-SYNC-004: +/-15m clock-skew guard", ok4, f"best_score={c4.state['MATH-G8-EN-001']['best_score']}, conflicts={c4.conflicts}"))

    # 5. Quiz score regression guard
    c5 = R7SyncCertifier(valid_l, valid_q)
    c5.ingest(fx["quizScoreRegressionGuard"]["events"], "R7-SYNC-005")
    full_timeline.extend(c5.timeline)
    ok5 = c5.state["EVS-G8-EN-001"]["best_score"] == fx["quizScoreRegressionGuard"]["expectedBestScore"]
    checks.append(("R7-SYNC-005: Quiz best_score monotonicity", ok5, f"best_score={c5.state['EVS-G8-EN-001']['best_score']}"))

    # 6. Poison-pill / dead-letter batch
    bad_events = materialize_corrupted_batch(fx["corruptedSyncBatch"]["events"], fx["corruptedSyncBatch"]["oversizedNoteLength"])
    c6 = R7SyncCertifier(valid_l, valid_q)
    c6.ingest(bad_events, "R7-SYNC-006")
    full_timeline.extend(c6.timeline)
    dead_letter_all.extend(c6.rejected)
    checks.append(("R7-SYNC-006: Poison-pill dead-letter isolation", c6.accepted == 2 and len(c6.rejected) == 5, f"accepted={c6.accepted}, dead_letter={len(c6.rejected)}"))

    # 7. Telugu UTF-8 byte-for-byte
    c7 = R7SyncCertifier(valid_l, valid_q)
    c7.ingest(fx["bilingualUtf8Integrity"]["events"], "R7-SYNC-007")
    full_timeline.extend(c7.timeline)
    exp_note = fx["bilingualUtf8Integrity"]["expectedExactNote"]
    act_note = c7.state["SCI-G8-TE-001"]["note"]
    ok7 = act_note.encode("utf-8") == exp_note.encode("utf-8") and bool(TELUGU_UNICODE_RE.search(act_note)) and c7.deduplicated == 1
    checks.append(("R7-SYNC-007: Telugu UTF-8 byte-for-byte", ok7, f"bytes={len(act_note.encode('utf-8'))}, dedup={c7.deduplicated}"))

    # 8. Retry/backoff schedule
    ok8, d8 = validate_retry_backoff(fx["retryBackoffSchedule"])
    checks.append(("R7-SYNC-008: Retry/backoff schedule", ok8, d8))

    # 9. 20-seed order-independence convergence proof
    conv_events = list(mid["events"]) + list(fx["multiDeviceConflict"]["events"]) + list(fx["quizScoreRegressionGuard"]["events"])
    conv_ok, conv_passed, conv_hashes = verify_20_seed_convergence(valid_l, valid_q, conv_events)
    checks.append(("CONV-20: 20-seed order-independence", conv_ok, f"{conv_passed}/20 seeds hash={conv_hashes[0]}"))

    live_result = {"status": "Pending Backend URL", "httpStatus": None, "error": None}
    if base_url:
        probe = probe_live_sync(base_url, fx["duplicateReplayBurst"]["events"][:2])
        live_result = {"status": "PASS" if probe["ok"] else "FAIL", "httpStatus": probe["httpStatus"], "error": probe["error"]}

    overall_pass = all(c[1] for c in checks) and (not base_url or live_result["status"] == "PASS")
    dedup_total = sum(1 for t in full_timeline if t["outcome"] == "DEDUPLICATED")
    conflict_total = sum(1 for t in full_timeline if t["outcome"] == "CONFLICT")
    dead_total = sum(1 for t in full_timeline if t["outcome"] == "DEAD_LETTER")

    metrics = {
        "generatedAtUtc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "overallStatus": "PASS" if overall_pass else "FAIL",
        "fixtureChecksPassed": sum(1 for c in checks if c[1]),
        "fixtureChecksTotal": len(checks),
        "convergenceSeedsPassed": conv_passed,
        "convergenceHash": conv_hashes[0],
        "eventsTested": len(full_timeline),
        "deduplicatedCount": dedup_total,
        "conflictsResolved": conflict_total,
        "deadLetterCount": dead_total,
        "teluguIntegrity": "VERIFIED" if ok7 else "FAILED",
        "liveSyncStatus": live_result["status"],
        "liveSyncError": live_result["error"],
        "checks": [{"name": n, "status": "PASS" if ok else "FAIL", "detail": d} for n, ok, d in checks],
        "deadLetter": dead_letter_all,
        "timeline": full_timeline,
    }
    METRICS_JSON_PATH.write_text(json.dumps(metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    rows = "\n".join(f"| {n} | **{'PASS' if ok else 'FAIL'}** | `{d}` |" for n, ok, d in checks)
    dl_rows = "\n".join(f"| `{d['eventId']}` | `{d['rule']}` | {d['detail']} |" for d in dead_letter_all)
    md = f"""# VidyaSetu – Round 7 Conflict-Safe Sync QA Report

- **Generated (UTC):** `{metrics['generatedAtUtc']}`
- **Overall Status:** `{metrics['overallStatus']}` (`{metrics['fixtureChecksPassed']}/{metrics['fixtureChecksTotal']}` checks passed)
- **Order-Independence Convergence:** **`{conv_passed}/20` seeds** → canonical SHA-256 prefix `{conv_hashes[0]}`
- **Live HTTP `/api/sync` Check:** `{live_result['status']}`{f" ({live_result['error']})" if live_result['error'] else ''}

## 1. Automated Sync Certification Table
| Scenario | Status | Detail |
| :--- | :--- | :--- |
{rows}

## 2. Dead-Letter Isolation Table
| Event ID | Reason Code | Detail |
| :--- | :--- | :--- |
{dl_rows}

## 3. Manual Verification Checklist (When Backend/Frontend Merge)
- **Charan (`POST /api/sync`):** Enforce `UNIQUE(event_id)`, validate ISO-8601 UTC timestamps, reject notes `>10,000` chars, and isolate malformed envelopes without failing valid siblings.
- **Nihitha (Offline Queue):** Retain events across mid-batch drops, apply exponential backoff (`1s -> 2s -> ...` capped at `30s`), and mark only acknowledged events `synced`.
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
        f"checks passed | convergence={m['convergenceSeedsPassed']}/20 | live={m['liveSyncStatus']}."
    )
    print(f"JSON: {METRICS_JSON_PATH.relative_to(ROOT_DIR)} | MD: {REPORT_MD_PATH.relative_to(ROOT_DIR)}")
    if m["liveSyncError"]:
        print(f"[INFO] Live probe error: {m['liveSyncError']}")
    sys.exit(0 if m["overallStatus"] == "PASS" else 1)


if __name__ == "__main__":
    main()
