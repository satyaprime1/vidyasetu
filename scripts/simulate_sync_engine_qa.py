"""Conflict-Safe Sync Stress Simulator for VidyaSetu QA (Python stdlib only).

Processes sample_data/sync_stress_scenarios.json through:
  - Offline queue staging, simulated mid-batch network drop, and retry pass.
  - Idempotent event_id deduplication.
  - Deterministic conflict resolution (monotonic status precedence + latest UTC
    timestamp, tie-broken stably by event_id).
  - Dead-letter isolation of malformed records so valid siblings still succeed.
Writes docs/sync-simulation-trace.json and docs/sync-qa-report.md.
"""

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
STRESS_PATH = ROOT_DIR / "sample_data" / "sync_stress_scenarios.json"
LESSONS_PATH = ROOT_DIR / "sample_data" / "lessons.json"
QUIZZES_PATH = ROOT_DIR / "sample_data" / "quizzes.json"
TRACE_JSON_PATH = ROOT_DIR / "docs" / "sync-simulation-trace.json"
REPORT_MD_PATH = ROOT_DIR / "docs" / "sync-qa-report.md"

TELUGU_UNICODE_RE = re.compile(r"[\u0C00-\u0C7F]")
STATUS_PRECEDENCE = {"not_started": 0, "in_progress": 1, "completed": 2}


def load_reference_ids():
    """Load valid lessonId and questionId sets from sample_data."""
    lessons_doc = json.loads(LESSONS_PATH.read_text(encoding="utf-8"))
    quizzes_doc = json.loads(QUIZZES_PATH.read_text(encoding="utf-8"))
    return (
        {l["lessonId"] for l in lessons_doc["lessons"]},
        {q["questionId"] for q in quizzes_doc["questions"]},
    )


def validate_event(event, valid_lesson_ids, valid_question_ids):
    """Return (is_valid, reason_code, message) for one sync event."""
    if not isinstance(event, dict):
        return False, "ERR_INVALID_OBJECT", "Event must be a JSON object."
    for key in ("event_id", "lesson_id", "event_type", "status", "timestamp_utc"):
        val = event.get(key)
        if not isinstance(val, str) or not val.strip():
            return False, f"ERR_MISSING_{key.upper()}", f"Missing or empty '{key}'."

    if event["lesson_id"] not in valid_lesson_ids:
        return False, "ERR_UNKNOWN_LESSON", f"Unknown lesson_id '{event['lesson_id']}'."

    if event["status"] not in STATUS_PRECEDENCE:
        return False, "ERR_INVALID_STATUS", f"Invalid status '{event['status']}'."

    if event["event_type"] == "study_note":
        note = event.get("note")
        if not isinstance(note, str) or not note.strip():
            return False, "ERR_EMPTY_NOTE", "Empty or whitespace-only study_note."

    if event["event_type"] == "quiz_attempt":
        qid = event.get("question_id")
        if qid is not None and qid not in valid_question_ids:
            return False, "ERR_UNKNOWN_QUESTION", f"Unknown question_id '{qid}'."
        score = event.get("score")
        max_score = event.get("max_score")
        if (
            isinstance(score, bool)
            or isinstance(max_score, bool)
            or not isinstance(score, int)
            or not isinstance(max_score, int)
            or max_score <= 0
            or not (0 <= score <= max_score)
        ):
            return False, "ERR_INVALID_SCORE", f"Score {score}/{max_score} out of range."

    return True, None, None


class SyncEngineSimulator:
    """Deterministic idempotent sync engine with dead-letter isolation."""

    def __init__(self, valid_lesson_ids, valid_question_ids):
        self.valid_lesson_ids = set(valid_lesson_ids)
        self.valid_question_ids = set(valid_question_ids)
        self.seen_event_ids = set()
        self.lesson_state = {}
        self.quiz_best = {}
        self.trace = []
        self.dead_letter = []

    def process_event(self, batch_id, event, attempt=1):
        """Process a single event and append an auditable trace row."""
        eid = event.get("event_id", "<missing>") if isinstance(event, dict) else "<invalid>"
        lid = event.get("lesson_id", "<missing>") if isinstance(event, dict) else "<invalid>"
        ts = event.get("timestamp_utc", "") if isinstance(event, dict) else ""

        ok, code, msg = validate_event(event, self.valid_lesson_ids, self.valid_question_ids)
        if not ok:
            record = {
                "batchId": batch_id,
                "eventId": eid,
                "lessonId": lid,
                "timestampUtc": ts,
                "outcome": "REJECTED",
                "reasonCode": code,
                "detail": msg,
                "attempt": attempt,
            }
            self.dead_letter.append(record)
            self.trace.append(record)
            return record

        if eid in self.seen_event_ids:
            record = {
                "batchId": batch_id,
                "eventId": eid,
                "lessonId": lid,
                "timestampUtc": ts,
                "outcome": "DEDUPLICATED",
                "reasonCode": "IDEMPOTENT_SKIP",
                "detail": "Duplicate event_id suppressed without mutating state.",
                "attempt": attempt,
            }
            self.trace.append(record)
            return record

        self.seen_event_ids.add(eid)
        outcome = "ACCEPTED"
        detail = f"Applied {event['event_type']} ({event['status']})."
        reason_code = "OK"

        cur = self.lesson_state.get(lid)
        inc_status = event["status"]
        inc_note = event.get("note")
        inc_key = (ts, eid)

        if cur is None:
            self.lesson_state[lid] = {
                "status": inc_status,
                "statusKey": inc_key,
                "note": inc_note if isinstance(inc_note, str) and inc_note.strip() else None,
                "noteKey": inc_key if isinstance(inc_note, str) and inc_note.strip() else ("", ""),
            }
        else:
            cur_rank = STATUS_PRECEDENCE[cur["status"]]
            inc_rank = STATUS_PRECEDENCE[inc_status]
            if inc_rank < cur_rank:
                outcome = "CONFLICT_RESOLVED"
                reason_code = "MONOTONIC_PRESERVED"
                detail = f"Kept '{cur['status']}' over incoming '{inc_status}'."
            elif inc_rank > cur_rank or (inc_rank == cur_rank and inc_key > cur["statusKey"]):
                cur["status"] = inc_status
                cur["statusKey"] = inc_key

            if isinstance(inc_note, str) and inc_note.strip():
                if inc_key > cur["noteKey"]:
                    if cur["note"] is not None and cur["noteKey"][0] == ts:
                        outcome = "CONFLICT_RESOLVED"
                        reason_code = "TIE_BREAK_EVENT_ID"
                        detail = f"Timestamp tie at {ts}; event_id '{eid}' won note update."
                    cur["note"] = inc_note
                    cur["noteKey"] = inc_key

        if event["event_type"] == "quiz_attempt":
            prev = self.quiz_best.get(lid, 0)
            self.quiz_best[lid] = max(prev, event["score"])

        record = {
            "batchId": batch_id,
            "eventId": eid,
            "lessonId": lid,
            "timestampUtc": ts,
            "outcome": outcome,
            "reasonCode": reason_code,
            "detail": detail,
            "attempt": attempt,
        }
        self.trace.append(record)
        return record

    def process_batches(self, batches):
        """Process batches in order with simulated mid-batch network drop + retry."""
        for batch in batches:
            batch_id = batch["batchId"]
            drop_at = batch.get("simulateNetworkDropAfter")
            events = batch["events"]
            if drop_at is not None and 0 < drop_at < len(events):
                for evt in events[:drop_at]:
                    self.process_event(batch_id, evt, attempt=1)
                # Retry pass replays the full batch after simulated drop
                for evt in events:
                    self.process_event(batch_id, evt, attempt=2)
            else:
                for evt in events:
                    self.process_event(batch_id, evt, attempt=1)

    def summary(self):
        counts = {"ACCEPTED": 0, "DEDUPLICATED": 0, "CONFLICT_RESOLVED": 0, "REJECTED": 0}
        for row in self.trace:
            counts[row["outcome"]] = counts.get(row["outcome"], 0) + 1
        te_notes = [
            st["note"]
            for st in self.lesson_state.values()
            if st.get("note") and TELUGU_UNICODE_RE.search(st["note"])
        ]
        return {
            "totalTraceRows": len(self.trace),
            "accepted": counts["ACCEPTED"],
            "deduplicated": counts["DEDUPLICATED"],
            "conflicted": counts["CONFLICT_RESOLVED"],
            "rejected": counts["REJECTED"],
            "uniqueAcceptedIds": len(self.seen_event_ids),
            "teluguNotesIntact": len(te_notes),
        }


def run_simulation():
    """Run full sync stress simulation and write trace JSON + Markdown report."""
    valid_lesson_ids, valid_question_ids = load_reference_ids()
    doc = json.loads(STRESS_PATH.read_text(encoding="utf-8"))
    batches = doc["batches"]
    total_queued = sum(len(b["events"]) for b in batches)

    engine = SyncEngineSimulator(valid_lesson_ids, valid_question_ids)
    engine.process_batches(batches)
    sm = engine.summary()

    # Check invariants
    invariants = {
        "atLeast40Events": total_queued >= 40,
        "zeroDuplicateIdsAccepted": sm["uniqueAcceptedIds"] == (sm["accepted"] + sm["conflicted"]),
        "deadLetterCapturedBadRecords": sm["rejected"] >= 5,
        "conflictsResolvedDeterministically": sm["conflicted"] >= 2,
        "teluguUnicodeNotesPreserved": sm["teluguNotesIntact"] >= 4,
    }
    overall_pass = all(invariants.values())

    output = {
        "generatedAtUtc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "overallStatus": "PASS" if overall_pass else "FAIL",
        "batchCount": len(batches),
        "totalQueuedEvents": total_queued,
        "summary": sm,
        "invariants": invariants,
        "deadLetter": engine.dead_letter,
        "trace": engine.trace,
    }
    TRACE_JSON_PATH.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    inv_rows = "\n".join(f"| `{k}` | {'PASS' if v else 'FAIL'} |" for k, v in invariants.items())
    md = f"""# VidyaSetu – Sync Stress QA Report

- **Generated (UTC):** `{output['generatedAtUtc']}`
- **Overall Status:** `{output['overallStatus']}`
- **Dataset:** `sample_data/sync_stress_scenarios.json` (`{len(batches)}` batches, `{total_queued}` queued events)

## 1. Reconciliation Summary
| Metric | Count |
| :--- | ---: |
| Total Trace Rows (incl. simulated retry pass) | {sm['totalTraceRows']} |
| Accepted (Clean) | {sm['accepted']} |
| Deduplicated (`IDEMPOTENT_SKIP`) | {sm['deduplicated']} |
| Conflict Resolved (`MONOTONIC` / `TIE_BREAK`) | {sm['conflicted']} |
| Rejected (Dead-Letter) | {sm['rejected']} |
| Unique Accepted `event_id`s | {sm['uniqueAcceptedIds']} |
| Telugu Unicode Notes Intact | {sm['teluguNotesIntact']} |

## 2. Invariant Checks
| Invariant | Result |
| :--- | :--- |
{inv_rows}
"""
    REPORT_MD_PATH.write_text(md, encoding="utf-8")
    return output


def main():
    out = run_simulation()
    sm = out["summary"]
    print(
        f"[{out['overallStatus']}] Sync stress simulation: queued={out['totalQueuedEvents']}, "
        f"accepted={sm['accepted']}, deduplicated={sm['deduplicated']}, "
        f"conflicted={sm['conflicted']}, rejected={sm['rejected']}."
    )
    print(f"Trace JSON: {TRACE_JSON_PATH.relative_to(ROOT_DIR)}")
    print(f"Report MD: {REPORT_MD_PATH.relative_to(ROOT_DIR)}")
    sys.exit(0 if out["overallStatus"] == "PASS" else 1)


if __name__ == "__main__":
    main()
