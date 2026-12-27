"""End-to-End Class 8 Student Journey QA Simulator (Python stdlib only).

Simulates a complete offline-to-online learning journey strictly against
sample_data/lessons.json and sample_data/quizzes.json:
  1. Initial online download into a simulated local vault.
  2. Offline reading, progress recording, bilingual notes, and quiz attempts.
  3. Edge-case injection (duplicate event_id, out-of-order timestamps, malformed event).
  4. Online reconnect with deterministic, conflict-safe deduplication & sync.
  5. Learning Insights aggregation & invariant checks.
  6. Markdown (docs/e2e-simulation-report.md) and JSON (docs/e2e-simulation-results.json) output.
"""

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
LESSONS_PATH = ROOT_DIR / "sample_data" / "lessons.json"
QUIZZES_PATH = ROOT_DIR / "sample_data" / "quizzes.json"
REPORT_MD_PATH = ROOT_DIR / "docs" / "e2e-simulation-report.md"
RESULTS_JSON_PATH = ROOT_DIR / "docs" / "e2e-simulation-results.json"

TELUGU_UNICODE_RE = re.compile(r"[\u0C00-\u0C7F]")
STATUS_PRECEDENCE = {
    "not_started": 0,
    "in_progress": 1,
    "completed": 2,
}
WEAK_TOPIC_THRESHOLD_PCT = 70.0


def download_vault(lessons_path: Path = LESSONS_PATH, quizzes_path: Path = QUIZZES_PATH):
    """Stage 1: Simulate initial online download of lessons and quizzes into local vault."""
    lessons_raw = lessons_path.read_text(encoding="utf-8")
    quizzes_raw = quizzes_path.read_text(encoding="utf-8")
    lessons_doc = json.loads(lessons_raw)
    quizzes_doc = json.loads(quizzes_raw)

    lessons = lessons_doc["lessons"]
    questions = quizzes_doc["questions"]
    vault_entries = []
    for lesson in lessons:
        entry_bytes = len(json.dumps(lesson, ensure_ascii=False).encode("utf-8"))
        vault_entries.append(
            {
                "lessonId": lesson["lessonId"],
                "languageCode": lesson["languageCode"],
                "topic": lesson["topic"],
                "bytes": entry_bytes,
                "downloadedAtUtc": "2026-12-27T05:30:00Z",
            }
        )

    total_bytes = len(lessons_raw.encode("utf-8")) + len(quizzes_raw.encode("utf-8"))
    return {
        "mode": "ONLINE_SEED",
        "lessons": {l["lessonId"]: l for l in lessons},
        "questions": {q["questionId"]: q for q in questions},
        "vaultEntries": vault_entries,
        "totalLessons": len(lessons),
        "totalQuizBankItems": len(questions),
        "totalBytes": total_bytes,
    }


def build_offline_event_queue(vault):
    """Stage 2 & 3: Build realistic offline study, quiz, note, and edge-case events."""
    questions = vault["questions"]
    sci_en_q1 = questions["QUIZ-SCI-ADV-EN-001"]
    sci_en_q2 = questions["QUIZ-SCI-ADV-EN-002"]
    sci_en_q3 = questions["QUIZ-SCI-ADV-EN-003"]
    math_en_q1 = questions["QUIZ-MATH-LIN-EN-001"]
    math_en_q2 = questions["QUIZ-MATH-LIN-EN-002"]
    math_en_q3 = questions["QUIZ-MATH-LIN-EN-003"]
    evs_te_q1 = questions["QUIZ-EVS-WAT-TE-001"]

    return [
        # Valid offline progress & bilingual study notes
        {
            "event_id": "sim-evt-001",
            "lesson_id": "SCI-G8-EN-001",
            "event_type": "lesson_status",
            "language_code": "en",
            "status": "completed",
            "note": "Understood chlorophyll absorbs sunlight and stomata exchange CO2.",
            "timestamp_utc": "2026-12-27T05:32:00Z",
        },
        {
            "event_id": "sim-evt-002",
            "lesson_id": "SCI-G8-TE-001",
            "event_type": "lesson_status",
            "language_code": "te",
            "status": "completed",
            "note": "కిరణజన్య సంయోగక్రియ సమీకరణం మరియు పత్రహరితం గురించి చదివాను.",
            "timestamp_utc": "2026-12-27T05:34:00Z",
        },
        # Out-of-order / stale tab conflict: in_progress arrives with later timestamp than completed on SCI-G8-EN-001
        {
            "event_id": "sim-evt-003",
            "lesson_id": "SCI-G8-EN-001",
            "event_type": "lesson_status",
            "language_code": "en",
            "status": "in_progress",
            "note": "Stale offline tab checkpoint arriving late.",
            "timestamp_utc": "2026-12-27T05:33:00Z",
        },
        # Rapid duplicate completion click (same event_id as sim-evt-002)
        {
            "event_id": "sim-evt-002",
            "lesson_id": "SCI-G8-TE-001",
            "event_type": "lesson_status",
            "language_code": "te",
            "status": "completed",
            "note": "Duplicate rapid click.",
            "timestamp_utc": "2026-12-27T05:34:01Z",
        },
        # Partial progress on Math lesson
        {
            "event_id": "sim-evt-004",
            "lesson_id": "MATH-G8-EN-001",
            "event_type": "lesson_status",
            "language_code": "en",
            "status": "in_progress",
            "note": "Practicing transposition steps.",
            "timestamp_utc": "2026-12-27T05:35:00Z",
        },
        # Quiz attempts: strong on Science (2/3), weak on Math (1/3), Telugu EVS answered right (1/1)
        {
            "event_id": "sim-quiz-001",
            "lesson_id": "SCI-G8-EN-002",
            "event_type": "quiz_attempt",
            "language_code": "en",
            "status": "completed",
            "answers": [
                {"questionId": sci_en_q1["questionId"], "selectedIndex": sci_en_q1["correctAnswerIndex"]},
                {"questionId": sci_en_q2["questionId"], "selectedIndex": sci_en_q2["correctAnswerIndex"]},
                {"questionId": sci_en_q3["questionId"], "selectedIndex": None},
            ],
            "timestamp_utc": "2026-12-27T05:36:00Z",
        },
        {
            "event_id": "sim-quiz-002",
            "lesson_id": "MATH-G8-EN-001",
            "event_type": "quiz_attempt",
            "language_code": "en",
            "status": "in_progress",
            "answers": [
                {"questionId": math_en_q1["questionId"], "selectedIndex": math_en_q1["correctAnswerIndex"]},
                {"questionId": math_en_q2["questionId"], "selectedIndex": (math_en_q2["correctAnswerIndex"] + 1) % 4},
                {"questionId": math_en_q3["questionId"], "selectedIndex": (math_en_q3["correctAnswerIndex"] + 1) % 4},
            ],
            "timestamp_utc": "2026-12-27T05:38:00Z",
        },
        # Duplicate quiz attempt retry
        {
            "event_id": "sim-quiz-002",
            "lesson_id": "MATH-G8-EN-001",
            "event_type": "quiz_attempt",
            "language_code": "en",
            "status": "in_progress",
            "answers": [
                {"questionId": math_en_q1["questionId"], "selectedIndex": math_en_q1["correctAnswerIndex"]},
            ],
            "timestamp_utc": "2026-12-27T05:38:05Z",
        },
        {
            "event_id": "sim-quiz-003",
            "lesson_id": "EVS-G8-TE-001",
            "event_type": "quiz_attempt",
            "language_code": "te",
            "status": "completed",
            "note": "నీటి సంరక్షణ క్విజ్ పూర్తి చేశాను.",
            "answers": [
                {"questionId": evs_te_q1["questionId"], "selectedIndex": evs_te_q1["correctAnswerIndex"]},
            ],
            "timestamp_utc": "2026-12-27T05:39:00Z",
        },
        # Malformed payload (missing lesson_id and empty event_id)
        {
            "event_id": "",
            "event_type": "lesson_status",
            "status": "completed",
            "timestamp_utc": "2026-12-27T05:40:00Z",
        },
    ]


def validate_queue_event(event, valid_lesson_ids):
    """Validate a single queued event payload before syncing."""
    if not isinstance(event, dict):
        return False, "Event must be a JSON object."
    for key in ("event_id", "lesson_id", "event_type", "status", "timestamp_utc"):
        val = event.get(key)
        if not isinstance(val, str) or not val.strip():
            return False, f"Missing or empty '{key}'."
    if event["lesson_id"] not in valid_lesson_ids:
        return False, f"Unknown lesson_id '{event['lesson_id']}'."
    if event["status"] not in STATUS_PRECEDENCE:
        return False, f"Invalid status '{event['status']}'."
    return True, None


def sync_events(events, valid_lesson_ids, questions_by_id):
    """Stage 4: Deterministically sort, validate, deduplicate, and merge queued events."""
    ordered = sorted(
        events,
        key=lambda e: (e.get("timestamp_utc", ""), e.get("event_id", "")),
    )
    seen_event_ids = set()
    accepted = []
    deduplicated = []
    conflicted = []
    rejected = []
    lesson_state = {}  # lesson_id -> {"status": ..., "timestamp_utc": ..., "note": ...}
    quiz_records = []

    for evt in ordered:
        ok, reason = validate_queue_event(evt, valid_lesson_ids)
        if not ok:
            rejected.append({"event": evt, "reason": reason})
            continue

        eid = evt["event_id"]
        if eid in seen_event_ids:
            deduplicated.append(eid)
            continue
        seen_event_ids.add(eid)
        accepted.append(evt)

        lid = evt["lesson_id"]
        inc_status = evt["status"]
        inc_ts = evt["timestamp_utc"]
        inc_note = evt.get("note")

        if lid not in lesson_state:
            lesson_state[lid] = {"status": inc_status, "timestamp_utc": inc_ts, "note": inc_note}
        else:
            cur = lesson_state[lid]
            cur_rank = STATUS_PRECEDENCE[cur["status"]]
            inc_rank = STATUS_PRECEDENCE[inc_status]
            if cur_rank != inc_rank and inc_rank < cur_rank:
                conflicted.append(
                    {
                        "event_id": eid,
                        "lesson_id": lid,
                        "kept": cur["status"],
                        "ignored": inc_status,
                        "reason": "Monotonic precedence preserved higher status.",
                    }
                )
            elif inc_rank > cur_rank or (inc_rank == cur_rank and inc_ts > cur["timestamp_utc"]):
                lesson_state[lid]["status"] = inc_status
                lesson_state[lid]["timestamp_utc"] = inc_ts
            if isinstance(inc_note, str) and inc_note.strip() and inc_ts >= cur["timestamp_utc"]:
                lesson_state[lid]["note"] = inc_note

        if evt["event_type"] == "quiz_attempt":
            answers = evt.get("answers", [])
            correct = 0
            wrong = 0
            unanswered = 0
            for ans in answers:
                q = questions_by_id.get(ans["questionId"])
                if not q:
                    continue
                sel = ans.get("selectedIndex")
                if sel is None:
                    unanswered += 1
                elif sel == q["correctAnswerIndex"]:
                    correct += 1
                else:
                    wrong += 1
            quiz_records.append(
                {
                    "event_id": eid,
                    "lesson_id": lid,
                    "correct": correct,
                    "wrong": wrong,
                    "unanswered": unanswered,
                    "total": len(answers),
                }
            )

    return {
        "acceptedCount": len(accepted),
        "deduplicatedCount": len(deduplicated),
        "conflictedCount": len(conflicted),
        "rejectedCount": len(rejected),
        "acceptedEventIds": [e["event_id"] for e in accepted],
        "deduplicatedEventIds": deduplicated,
        "conflicts": conflicted,
        "rejected": rejected,
        "lessonState": lesson_state,
        "quizRecords": quiz_records,
    }


def compute_learning_insights(vault, sync_result):
    """Stage 5: Compute clamped completion %, per-topic accuracy, weak topics, and Unicode check."""
    total_lessons = vault["totalLessons"]
    lessons_by_id = vault["lessons"]
    lesson_state = sync_result["lessonState"]

    completed_ids = sorted(
        lid for lid, st in lesson_state.items() if st["status"] == "completed"
    )
    in_progress_ids = sorted(
        lid for lid, st in lesson_state.items() if st["status"] == "in_progress"
    )
    raw_pct = (len(completed_ids) / total_lessons * 100.0) if total_lessons > 0 else 0.0
    completion_pct = round(max(0.0, min(100.0, raw_pct)), 2)

    topic_stats = {}
    for rec in sync_result["quizRecords"]:
        lid = rec["lesson_id"]
        topic = lessons_by_id[lid]["topic"]
        stats = topic_stats.setdefault(topic, {"correct": 0, "total": 0})
        stats["correct"] += rec["correct"]
        stats["total"] += rec["total"]

    per_topic_accuracy = {}
    weak_topics = []
    for topic, st in sorted(topic_stats.items()):
        acc = round((st["correct"] / st["total"]) * 100.0, 2) if st["total"] > 0 else 0.0
        per_topic_accuracy[topic] = acc
        if acc < WEAK_TOPIC_THRESHOLD_PCT:
            weak_topics.append(topic)

    telugu_notes_preserved = all(
        bool(TELUGU_UNICODE_RE.search(st["note"]))
        for lid, st in lesson_state.items()
        if lessons_by_id[lid]["languageCode"] == "te" and st.get("note")
    )

    return {
        "totalLessons": total_lessons,
        "completedCount": len(completed_ids),
        "inProgressCount": len(in_progress_ids),
        "completedLessonIds": completed_ids,
        "inProgressLessonIds": in_progress_ids,
        "completionPercent": completion_pct,
        "perTopicAccuracyPercent": per_topic_accuracy,
        "weakTopicsNeedingRevision": weak_topics,
        "teluguUnicodePreserved": telugu_notes_preserved,
    }


def run_simulation():
    """Execute the full end-to-end journey simulation and return structured results."""
    generated_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    vault = download_vault()
    queue = build_offline_event_queue(vault)
    sync_result = sync_events(queue, vault["lessons"].keys(), vault["questions"])
    insights = compute_learning_insights(vault, sync_result)

    invariants = {
        "vaultLoaded": vault["totalLessons"] == 10 and vault["totalQuizBankItems"] == 24,
        "duplicatesSuppressed": sync_result["deduplicatedCount"] == 2,
        "conflictsResolvedDeterministically": sync_result["conflictedCount"] >= 1,
        "malformedRejectedSafely": sync_result["rejectedCount"] == 1,
        "completionPercentClamped": 0.0 <= insights["completionPercent"] <= 100.0,
        "teluguUnicodePreserved": insights["teluguUnicodePreserved"],
        "weakTopicsFlagged": len(insights["weakTopicsNeedingRevision"]) >= 1,
    }
    overall_pass = all(invariants.values())

    return {
        "generatedAtUtc": generated_utc,
        "overallStatus": "PASS" if overall_pass else "FAIL",
        "vaultSummary": {
            "totalLessons": vault["totalLessons"],
            "totalQuizBankItems": vault["totalQuizBankItems"],
            "totalBytes": vault["totalBytes"],
            "totalKB": round(vault["totalBytes"] / 1024, 2),
        },
        "queuedEventCount": len(queue),
        "syncSummary": {
            "acceptedCount": sync_result["acceptedCount"],
            "deduplicatedCount": sync_result["deduplicatedCount"],
            "conflictedCount": sync_result["conflictedCount"],
            "rejectedCount": sync_result["rejectedCount"],
            "acceptedEventIds": sync_result["acceptedEventIds"],
            "deduplicatedEventIds": sync_result["deduplicatedEventIds"],
            "conflicts": sync_result["conflicts"],
            "rejectedReasons": [r["reason"] for r in sync_result["rejected"]],
        },
        "learningInsights": insights,
        "invariants": invariants,
    }


def write_reports(results):
    """Write machine-readable JSON log and clean Markdown report."""
    RESULTS_JSON_PATH.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    vs = results["vaultSummary"]
    ss = results["syncSummary"]
    li = results["learningInsights"]
    topic_rows = "\n".join(
        f"| {topic} | {acc:.2f}% | {'Needs Revision' if topic in li['weakTopicsNeedingRevision'] else 'On Track'} |"
        for topic, acc in li["perTopicAccuracyPercent"].items()
    )
    inv_rows = "\n".join(
        f"| `{name}` | {'PASS' if ok else 'FAIL'} |"
        for name, ok in results["invariants"].items()
    )

    md = f"""# VidyaSetu – End-to-End Student Journey Simulation Report

- **Generated (UTC):** `{results['generatedAtUtc']}`
- **Overall Result:** `{results['overallStatus']}`
- **Dataset:** `sample_data/lessons.json` + `sample_data/quizzes.json` (illustrative simulation, not live Flask/React traffic)

## 1. Online Vault Seed
- **Lessons Cached:** `{vs['totalLessons']}` (`5` English + `5` Telugu)
- **Quiz Bank Items Cached:** `{vs['totalQuizBankItems']}`
- **Total Core Footprint:** `{vs['totalBytes']:,}` bytes (`{vs['totalKB']:.2f} KB`)

## 2. Offline-to-Online Sync Summary (`{results['queuedEventCount']}` Queued Events)
| Category | Count | Details |
| :--- | ---: | :--- |
| Accepted | {ss['acceptedCount']} | {', '.join(f'`{i}`' for i in ss['acceptedEventIds'])} |
| Deduplicated | {ss['deduplicatedCount']} | {', '.join(f'`{i}`' for i in ss['deduplicatedEventIds'])} |
| Conflicts Resolved | {ss['conflictedCount']} | Monotonic status precedence preserved `completed` |
| Malformed Rejected | {ss['rejectedCount']} | {'; '.join(ss['rejectedReasons'])} |

## 3. Learning Insights
- **Completed Lessons:** `{li['completedCount']} / {li['totalLessons']}` (`{li['completionPercent']:.2f}%`)
- **In-Progress Lessons:** `{li['inProgressCount']}`
- **Weak Topics Needing Revision (`< 70%`):** {', '.join(f'`{t}`' for t in li['weakTopicsNeedingRevision']) or 'None'}
- **Telugu Unicode Preserved End-to-End:** `{'YES' if li['teluguUnicodePreserved'] else 'NO'}`

| Topic | Quiz Accuracy | Status |
| :--- | ---: | :--- |
{topic_rows}

## 4. Invariant Verification
| Invariant | Result |
| :--- | :--- |
{inv_rows}
"""
    REPORT_MD_PATH.write_text(md, encoding="utf-8")


def run_and_write_reports():
    """Convenience entry point for run_qa_checks.py."""
    results = run_simulation()
    write_reports(results)
    return results


def main():
    results = run_and_write_reports()
    ss = results["syncSummary"]
    li = results["learningInsights"]
    print(
        f"[{results['overallStatus']}] E2E journey simulation: "
        f"accepted={ss['acceptedCount']}, deduplicated={ss['deduplicatedCount']}, "
        f"conflicts={ss['conflictedCount']}, rejected={ss['rejectedCount']}, "
        f"completion={li['completionPercent']:.1f}%, "
        f"weak_topics={len(li['weakTopicsNeedingRevision'])}."
    )
    print(f"Markdown report: {REPORT_MD_PATH.relative_to(ROOT_DIR)}")
    print(f"JSON log: {RESULTS_JSON_PATH.relative_to(ROOT_DIR)}")
    sys.exit(0 if results["overallStatus"] == "PASS" else 1)


if __name__ == "__main__":
    main()
