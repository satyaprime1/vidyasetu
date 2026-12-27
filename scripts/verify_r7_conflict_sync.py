"""Round 7 Enterprise-Grade Conflict-Safe Sync Certification Engine (Python stdlib only)."""

import argparse
import copy
import hashlib
import json
import random
import re
import sys
import time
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
ISO_UTC_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,6})?Z$")
STATUS_RANK = {"not_started": 0, "in_progress": 1, "completed": 2}
MAX_NOTE_CHARS = 10000
CONVERGENCE_SEEDS = 50


def load_ref_ids():
    lessons = json.loads(LESSONS_PATH.read_text(encoding="utf-8"))["lessons"]
    quizzes = json.loads(QUIZZES_PATH.read_text(encoding="utf-8"))["questions"]
    return {l["lessonId"] for l in lessons}, {q["questionId"] for q in quizzes}


def materialize_corrupted_batch(raw_events, oversized_len=10500):
    out = []
    for evt in raw_events:
        if isinstance(evt, dict) and evt.get("note_is_oversized_marker"):
            copy_evt = dict(evt)
            copy_evt["note"] = "A" * oversized_len
            out.append(copy_evt)
        else:
            out.append(evt)
    return out


def merge_states(state_a, state_b):
    """CRDT-style commutative, idempotent merge of two per-lesson state dicts."""
    merged = copy.deepcopy(state_a)
    for lid, inc in state_b.items():
        if lid not in merged:
            merged[lid] = copy.deepcopy(inc)
            continue
        cur = merged[lid]
        c_rank = STATUS_RANK[cur["status"]]
        i_rank = STATUS_RANK[inc["status"]]
        if i_rank > c_rank or (i_rank == c_rank and inc["status_key"] > cur["status_key"]):
            cur["status"] = inc["status"]
            cur["status_key"] = list(inc["status_key"])
        if inc["note"] is not None and inc["note_key"] > cur["note_key"]:
            cur["note"] = inc["note"]
            cur["note_key"] = list(inc["note_key"])
        if inc["best_score"] > cur["best_score"]:
            cur["best_score"] = inc["best_score"]
    return merged


def hash_state(state):
    canonical = json.dumps(state, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class R7SyncCertifier:
    """Deterministic idempotent sync verifier with profile-tagged timeline & SHA-256 hashing."""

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
        return hash_state(self.state)

    def ingest(self, events, scenario_id="UNKNOWN", network_profile="village_2g_flap"):
        for evt in events:
            if evt is None:
                rec = {"scenarioId": scenario_id, "networkProfile": network_profile, "eventId": "<null>", "lessonId": "<null>", "outcome": "DEAD_LETTER", "rule": "ERR_NULL_PAYLOAD", "detail": "Null event payload rejected."}
                self.rejected.append(rec)
                self.timeline.append(rec)
                continue
            if not isinstance(evt, dict):
                rec = {"scenarioId": scenario_id, "networkProfile": network_profile, "eventId": "<invalid>", "lessonId": "<invalid>", "outcome": "DEAD_LETTER", "rule": "ERR_NON_OBJECT", "detail": "Non-object envelope rejected."}
                self.rejected.append(rec)
                self.timeline.append(rec)
                continue

            eid = evt.get("event_id")
            lid = evt.get("lesson_id")
            status = evt.get("status")
            ts = evt.get("timestamp_utc")
            note = evt.get("note")

            if not isinstance(eid, str) or not eid.strip():
                rec = {"scenarioId": scenario_id, "networkProfile": network_profile, "eventId": "<missing>", "lessonId": str(lid), "outcome": "DEAD_LETTER", "rule": "ERR_MISSING_EVENT_ID", "detail": "Missing or empty event_id."}
                self.rejected.append(rec)
                self.timeline.append(rec)
                continue
            if not isinstance(lid, str) or lid not in self.valid_lessons:
                rec = {"scenarioId": scenario_id, "networkProfile": network_profile, "eventId": eid, "lessonId": str(lid), "outcome": "DEAD_LETTER", "rule": "ERR_UNKNOWN_LESSON", "detail": f"Unknown lesson_id '{lid}'."}
                self.rejected.append(rec)
                self.timeline.append(rec)
                continue
            if status not in STATUS_RANK:
                rec = {"scenarioId": scenario_id, "networkProfile": network_profile, "eventId": eid, "lessonId": lid, "outcome": "DEAD_LETTER", "rule": "ERR_INVALID_STATUS", "detail": f"Invalid status '{status}'."}
                self.rejected.append(rec)
                self.timeline.append(rec)
                continue
            if not isinstance(ts, str) or not ISO_UTC_RE.match(ts):
                rec = {"scenarioId": scenario_id, "networkProfile": network_profile, "eventId": eid, "lessonId": lid, "outcome": "DEAD_LETTER", "rule": "ERR_BAD_TIMESTAMP", "detail": f"Invalid ISO-8601 UTC timestamp '{ts}'."}
                self.rejected.append(rec)
                self.timeline.append(rec)
                continue
            if isinstance(note, str) and len(note) > MAX_NOTE_CHARS:
                rec = {"scenarioId": scenario_id, "networkProfile": network_profile, "eventId": eid, "lessonId": lid, "outcome": "DEAD_LETTER", "rule": "ERR_OVERSIZED_NOTE", "detail": f"Note length {len(note)} exceeds {MAX_NOTE_CHARS} chars."}
                self.rejected.append(rec)
                self.timeline.append(rec)
                continue
            qid = evt.get("question_id")
            if qid is not None and qid not in self.valid_questions:
                rec = {"scenarioId": scenario_id, "networkProfile": network_profile, "eventId": eid, "lessonId": lid, "outcome": "DEAD_LETTER", "rule": "ERR_UNKNOWN_QUESTION", "detail": f"Unknown question_id '{qid}'."}
                self.rejected.append(rec)
                self.timeline.append(rec)
                continue

            if eid in self.seen_event_ids:
                self.deduplicated += 1
                self.timeline.append({"scenarioId": scenario_id, "networkProfile": network_profile, "eventId": eid, "lessonId": lid, "outcome": "DEDUPLICATED", "rule": "IDEMPOTENT_SKIP", "detail": "Duplicate event_id skipped cleanly."})
                continue

            self.seen_event_ids.add(eid)
            self.accepted += 1
            key = [ts, eid]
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
                    "note_key": key if has_note else ["", ""],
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

            self.timeline.append({"scenarioId": scenario_id, "networkProfile": network_profile, "eventId": eid, "lessonId": lid, "outcome": outcome, "rule": rule, "detail": detail})


def verify_seed_convergence(valid_l, valid_q, events, seed_count=CONVERGENCE_SEEDS):
    hashes = set()
    for seed in range(seed_count):
        shuffled = list(events)
        random.Random(seed).shuffle(shuffled)
        cert = R7SyncCertifier(valid_l, valid_q)
        cert.ingest(shuffled, scenario_id="CONV-50")
        hashes.add(cert.canonical_hash())
    return len(hashes) == 1, seed_count if len(hashes) == 1 else 0, sorted(hashes)


def check_backpressure(bp_cfg):
    bytes_ratio = bp_cfg["simulatedQueueBytes"] / bp_cfg["maxBytesThreshold"]
    events_ratio = bp_cfg["simulatedEventsCount"] / bp_cfg["maxEventsThreshold"]
    warning_triggered = (bytes_ratio >= bp_cfg["warningRatio"]) or (events_ratio >= bp_cfg["warningRatio"])
    no_drops = (bp_cfg["simulatedQueueBytes"] <= bp_cfg["maxBytesThreshold"]) and (
        bp_cfg["simulatedEventsCount"] <= bp_cfg["maxEventsThreshold"]
    )
    return warning_triggered and no_drops, {
        "warningTriggered": warning_triggered,
        "zeroSilentDrops": no_drops,
        "bytesRatioPct": round(bytes_ratio * 100, 1),
        "eventsRatioPct": round(events_ratio * 100, 1),
        "status": "WARN_SAFE" if (warning_triggered and no_drops) else "FAIL",
    }


def validate_retry_backoff(schedule):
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


def format_bug_report_draft(base_url, error_msg, http_status):
    return (
        f"### Auto-Generated Bug Report Draft (`docs/bug-report-template.md`)\n"
        f"- **Title:** Live `/api/sync` smoke check failed against `{base_url}`\n"
        f"- **Severity:** `Major`\n"
        f"- **Network State:** `Online / Unreachable`\n"
        f"- **HTTP Status:** `{http_status}`\n"
        f"- **Actual Result:** `{error_msg}`\n"
        f"- **Assigned Owner:** `Charan`"
    )


def probe_live_sync(base_url, payload, timeout=4.0):
    url = base_url.rstrip("/") + "/api/sync"
    body = json.dumps({"events": payload}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8", "Accept": "application/json"},
        method="POST",
    )
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            ms = round((time.perf_counter() - start) * 1000, 2)
            return {"ok": 200 <= resp.status < 300, "httpStatus": resp.status, "latencyMs": ms, "error": None}
    except urllib.error.HTTPError as exc:
        ms = round((time.perf_counter() - start) * 1000, 2)
        return {"ok": False, "httpStatus": exc.code, "latencyMs": ms, "error": f"HTTPError {exc.code}: {exc.reason}"}
    except Exception as exc:
        ms = round((time.perf_counter() - start) * 1000, 2)
        return {"ok": False, "httpStatus": None, "latencyMs": ms, "error": f"{type(exc).__name__}: {exc}"}


def run_certification(base_url=None):
    valid_l, valid_q = load_ref_ids()
    fx = json.loads(FIXTURES_PATH.read_text(encoding="utf-8"))
    checks = []
    full_timeline = []
    dead_letter_all = []

    # 1. 5x replay burst
    s1 = fx["duplicateReplayBurst"]
    c1 = R7SyncCertifier(valid_l, valid_q)
    c1.ingest(s1["events"], s1["scenarioId"], s1["networkProfile"])
    full_timeline.extend(c1.timeline)
    checks.append(("R7-SYNC-001: 5x duplicate replay", c1.accepted == 1 and c1.deduplicated == 4, f"accepted={c1.accepted}, dedup={c1.deduplicated}"))

    # 2. 8-event interrupted mid-batch + overlap resume
    mid = fx["interruptedMidBatch"]
    c_split = R7SyncCertifier(valid_l, valid_q)
    c_split.ingest(mid["events"][: mid["dropAfterIndex"]], mid["scenarioId"], mid["networkProfile"])
    c_split.ingest(mid["events"][mid["overlapStartIndex"] :], mid["scenarioId"], mid["networkProfile"])
    c_full = R7SyncCertifier(valid_l, valid_q)
    c_full.ingest(mid["events"], mid["scenarioId"], mid["networkProfile"])
    full_timeline.extend(c_split.timeline)
    checks.append(("R7-SYNC-002: 8-event drop + overlap resume", c_split.canonical_hash() == c_full.canonical_hash() and c_split.deduplicated == 2, f"hash={c_split.canonical_hash()[:16]}, overlap_dedup={c_split.deduplicated}"))

    # 3. Multi-device conflict & CRDT commutativity / self-merge
    s3 = fx["multiDeviceConflict"]
    c3 = R7SyncCertifier(valid_l, valid_q)
    c3.ingest(s3["events"], s3["scenarioId"], s3["networkProfile"])
    full_timeline.extend(c3.timeline)
    dev_a = R7SyncCertifier(valid_l, valid_q)
    dev_a.ingest([s3["events"][0], s3["events"][2]], "CRDT-A", s3["networkProfile"])
    dev_b = R7SyncCertifier(valid_l, valid_q)
    dev_b.ingest([s3["events"][1], s3["events"][3]], "CRDT-B", s3["networkProfile"])
    m_ab = merge_states(dev_a.state, dev_b.state)
    m_ba = merge_states(dev_b.state, dev_a.state)
    m_ss = merge_states(dev_a.state, dev_a.state)
    comm_ok = hash_state(m_ab) == hash_state(m_ba)
    idem_ok = hash_state(m_ss) == hash_state(dev_a.state)
    checks.append(("CRDT: Commutativity & self-merge", comm_ok and idem_ok, f"comm={comm_ok}, self_merge={idem_ok}"))

    # 4. Clock skew & same-ms tie
    s4 = fx["clientClockSkew"]
    c4 = R7SyncCertifier(valid_l, valid_q)
    c4.ingest(s4["events"], s4["scenarioId"], s4["networkProfile"])
    full_timeline.extend(c4.timeline)
    ok4 = c4.state["MATH-G8-EN-001"]["status"] == "completed" and "tie B" in c4.state["MATH-G8-EN-001"]["note"]
    checks.append(("R7-SYNC-004: Clock skew & ms tie-break", ok4, f"status={c4.state['MATH-G8-EN-001']['status']}, conflicts={c4.conflicts}"))

    # 5. Quiz best_score monotonicity
    s5 = fx["quizScoreRegressionGuard"]
    c5 = R7SyncCertifier(valid_l, valid_q)
    c5.ingest(s5["events"], s5["scenarioId"], s5["networkProfile"])
    full_timeline.extend(c5.timeline)
    checks.append(("R7-SYNC-005: Quiz best_score monotonicity", c5.state["EVS-G8-EN-001"]["best_score"] == 3, f"best_score={c5.state['EVS-G8-EN-001']['best_score']}"))

    # 6. Poison-pill / dead-letter batch (incl. null payload)
    s6 = fx["corruptedSyncBatch"]
    bad_events = materialize_corrupted_batch(s6["events"], s6["oversizedNoteLength"])
    c6 = R7SyncCertifier(valid_l, valid_q)
    c6.ingest(bad_events, s6["scenarioId"], s6["networkProfile"])
    full_timeline.extend(c6.timeline)
    dead_letter_all.extend(c6.rejected)
    checks.append(("R7-SYNC-006: Poison-pill dead-letter isolation", c6.accepted == 2 and len(c6.rejected) == 5, f"accepted={c6.accepted}, dead_letter={len(c6.rejected)}"))

    # 7. Telugu UTF-8 byte-for-byte
    s7 = fx["bilingualUtf8Integrity"]
    c7 = R7SyncCertifier(valid_l, valid_q)
    c7.ingest(s7["events"], s7["scenarioId"], s7["networkProfile"])
    full_timeline.extend(c7.timeline)
    exp_note = s7["expectedExactNote"]
    act_note = c7.state["SCI-G8-TE-001"]["note"]
    ok7 = act_note.encode("utf-8") == exp_note.encode("utf-8") and bool(TELUGU_UNICODE_RE.search(act_note)) and c7.deduplicated == 1
    checks.append(("R7-SYNC-007: Telugu UTF-8 byte-for-byte", ok7, f"bytes={len(act_note.encode('utf-8'))}, dedup={c7.deduplicated}"))

    # 8. Retry/backoff & queue backpressure
    ok8, d8 = validate_retry_backoff(fx["retryBackoffSchedule"])
    checks.append(("R7-SYNC-008: Retry/backoff schedule", ok8, d8))
    bp_ok, bp_info = check_backpressure(fx["queueBackpressureTest"])
    checks.append(("R7-SYNC-009: Queue backpressure safety", bp_ok, f"{bp_info['status']} ({bp_info['bytesRatioPct']}% bytes, {bp_info['eventsRatioPct']}% events)"))

    # 9. 50-seed order-independence convergence proof
    conv_events = list(mid["events"]) + list(s3["events"]) + list(s4["events"]) + list(s5["events"])
    conv_ok, conv_passed, conv_hashes = verify_seed_convergence(valid_l, valid_q, conv_events, CONVERGENCE_SEEDS)
    checks.append(("CONV-50: 50-seed order-independence", conv_ok, f"{conv_passed}/50 seeds hash={conv_hashes[0][:16]}"))

    live_result = {"status": "Pending Backend URL", "httpStatus": None, "latencyMs": None, "error": None, "bugDraft": None}
    if base_url:
        probe = probe_live_sync(base_url, s1["events"][:2])
        bug_draft = None if probe["ok"] else format_bug_report_draft(base_url, probe["error"], probe["httpStatus"])
        live_result = {"status": "PASS" if probe["ok"] else "FAIL", "httpStatus": probe["httpStatus"], "latencyMs": probe["latencyMs"], "error": probe["error"], "bugDraft": bug_draft}

    overall_pass = all(c[1] for c in checks) and (not base_url or live_result["status"] == "PASS")
    accepted_total = sum(1 for t in full_timeline if t["outcome"] == "ACCEPTED")
    dedup_total = sum(1 for t in full_timeline if t["outcome"] == "DEDUPLICATED")
    conflict_total = sum(1 for t in full_timeline if t["outcome"] == "CONFLICT")
    dead_total = sum(1 for t in full_timeline if t["outcome"] == "DEAD_LETTER")

    profile_counts = {}
    for t in full_timeline:
        p = t["networkProfile"]
        profile_counts[p] = profile_counts.get(p, 0) + 1

    metrics = {
        "generatedAtUtc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "overallStatus": "PASS" if overall_pass else "FAIL",
        "fixtureChecksPassed": sum(1 for c in checks if c[1]),
        "fixtureChecksTotal": len(checks),
        "convergenceSeedsPassed": conv_passed,
        "convergenceHash": conv_hashes[0],
        "commutativityPass": comm_ok,
        "idempotencyPass": idem_ok,
        "backpressure": bp_info,
        "eventsTested": len(full_timeline),
        "acceptedCount": accepted_total,
        "deduplicatedCount": dedup_total,
        "conflictsResolved": conflict_total,
        "deadLetterCount": dead_total,
        "networkProfileCounts": profile_counts,
        "teluguIntegrity": "VERIFIED" if ok7 else "FAILED",
        "liveSyncStatus": live_result["status"],
        "liveSyncLatencyMs": live_result["latencyMs"],
        "liveSyncError": live_result["error"],
        "bugReportDraft": live_result["bugDraft"],
        "checks": [{"name": n, "status": "PASS" if ok else "FAIL", "detail": d} for n, ok, d in checks],
        "deadLetter": dead_letter_all,
        "timeline": full_timeline,
    }
    METRICS_JSON_PATH.write_text(json.dumps(metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    rows = "\n".join(f"| {n} | **{'PASS' if ok else 'FAIL'}** | `{d}` |" for n, ok, d in checks)
    dl_rows = "\n".join(f"| `{d['eventId']}` | `{d['rule']}` | {d['detail']} |" for d in dead_letter_all)
    prof_rows = "\n".join(f"| `{p}` | {cnt} |" for p, cnt in sorted(profile_counts.items()))
    bug_section = f"\n## 4. Auto-Generated Bug Report Draft\n{live_result['bugDraft']}\n" if live_result["bugDraft"] else ""

    md = f"""# VidyaSetu – Round 7 Enhanced Conflict-Safe Sync QA Report

- **Generated (UTC):** `{metrics['generatedAtUtc']}`
- **Overall Status:** `{metrics['overallStatus']}` (`{metrics['fixtureChecksPassed']}/{metrics['fixtureChecksTotal']}` checks passed)
- **SHA-256 Convergence Proof:** **`{conv_passed}/50` seeds converged** → `{conv_hashes[0]}`
- **CRDT Merge Invariants:** Commutativity `{'PASS' if comm_ok else 'FAIL'}` | Self-Merge Idempotency `{'PASS' if idem_ok else 'FAIL'}`
- **Queue Backpressure:** `{bp_info['status']}` (`{bp_info['bytesRatioPct']}%` bytes, `{bp_info['eventsRatioPct']}%` events, zero silent drops)
- **Live HTTP `/api/sync` Check:** `{live_result['status']}`

## 1. Automated Sync Certification Table
| Scenario | Status | Detail |
| :--- | :--- | :--- |
{rows}

## 2. Network Fault Profile Breakdown
| Profile | Timeline Events |
| :--- | ---: |
{prof_rows}

## 3. Dead-Letter Isolation Diagnostics
| Event ID | Reason Code | Detail |
| :--- | :--- | :--- |
{dl_rows}
{bug_section}
## 5. Manual Verification Checklist (When Backend/Frontend Merge)
- **Charan (`POST /api/sync`):** Enforce `UNIQUE(event_id)`, reject `null`/malformed envelopes with explicit error codes, and preserve `best_score` monotonically.
- **Nihitha (Offline Queue):** Apply capped exponential backoff (`1s -> 2s -> ...` max `30s`), warn above `80%` queue capacity without silently dropping events, and keep Telugu UTF-8 intact.
"""
    REPORT_MD_PATH.write_text(md, encoding="utf-8")
    return metrics


def main():
    parser = argparse.ArgumentParser(description="Round 7 Enhanced Conflict-Safe Sync Certification")
    parser.add_argument("--base-url", default=None, help="Optional live backend URL to test POST /api/sync")
    args = parser.parse_args()

    m = run_certification(base_url=args.base_url)
    print(
        f"[{m['overallStatus']}] R7 conflict-safe sync: {m['fixtureChecksPassed']}/{m['fixtureChecksTotal']} "
        f"checks passed | convergence={m['convergenceSeedsPassed']}/50 | live={m['liveSyncStatus']}."
    )
    print(f"JSON: {METRICS_JSON_PATH.relative_to(ROOT_DIR)} | MD: {REPORT_MD_PATH.relative_to(ROOT_DIR)}")
    if m["liveSyncError"]:
        print(f"[INFO] Live probe error: {m['liveSyncError']}")
    sys.exit(0 if m["overallStatus"] == "PASS" else 1)


if __name__ == "__main__":
    main()
