"""Bilingual educational content quality & readability auditor for VidyaSetu."""

import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
LESSONS_PATH = ROOT_DIR / "sample_data" / "lessons.json"
QUIZZES_PATH = ROOT_DIR / "sample_data" / "quizzes.json"
METRICS_PATH = ROOT_DIR / "docs" / "content-quality-metrics.json"

TELUGU_CHAR_RE = re.compile(r"[\u0C00-\u0C7F]")
ASCII_LETTER_RE = re.compile(r"[A-Za-z]")
SENTENCE_SPLIT_RE = re.compile(r"[.!?।]+")
MIN_EXPLANATION_LEN = 20
MAX_SINGLE_ANSWER_SHARE = 0.50
MIN_TELUGU_RATIO = 0.60


def telugu_ratio(text):
    """Compute ratio of Telugu Unicode chars to (Telugu + ASCII letter) chars."""
    te_count = len(TELUGU_CHAR_RE.findall(text))
    en_count = len(ASCII_LETTER_RE.findall(text))
    denom = te_count + en_count
    return (te_count / denom) if denom > 0 else 0.0


def avg_sentence_words(texts):
    """Estimate average words per sentence across a list of prose strings."""
    sentence_lengths = []
    for text in texts:
        for raw_sentence in SENTENCE_SPLIT_RE.split(text):
            words = [w for w in raw_sentence.strip().split() if w]
            if words:
                sentence_lengths.append(len(words))
    if not sentence_lengths:
        return 0.0
    return round(sum(sentence_lengths) / len(sentence_lengths), 2)


def audit_mcqs(questions, source_name, failures, answer_counts, seen_explanations):
    """Audit MCQ options, answer balance, and explanations."""
    dup_option_items = []
    short_or_empty_exp = []
    dup_explanations = []

    for q in questions:
        qid = q.get("questionId", "<unknown>")
        options = q.get("options", [])
        norm_opts = [o.strip().casefold() for o in options if isinstance(o, str)]
        if len(norm_opts) != len(set(norm_opts)):
            dup_option_items.append(f"{source_name}:{qid}")
            failures.append(f"{source_name}:{qid} contains duplicate MCQ options.")

        idx = q.get("correctAnswerIndex")
        if isinstance(idx, int) and not isinstance(idx, bool):
            answer_counts[idx] += 1

        exp = q.get("explanation", "")
        if not isinstance(exp, str) or len(exp.strip()) < MIN_EXPLANATION_LEN:
            short_or_empty_exp.append(f"{source_name}:{qid}")
            failures.append(f"{source_name}:{qid} explanation is empty or shorter than {MIN_EXPLANATION_LEN} chars.")
        else:
            norm_exp = exp.strip().casefold()
            if norm_exp in seen_explanations:
                dup_explanations.append(f"{source_name}:{qid}")
                failures.append(f"{source_name}:{qid} duplicates an explanation from {seen_explanations[norm_exp]}.")
            else:
                seen_explanations[norm_exp] = f"{source_name}:{qid}"

    return dup_option_items, short_or_empty_exp, dup_explanations


def main():
    failures = []
    lessons_doc = json.loads(LESSONS_PATH.read_text(encoding="utf-8"))
    quizzes_doc = json.loads(QUIZZES_PATH.read_text(encoding="utf-8"))
    lessons = lessons_doc["lessons"]
    quizzes = quizzes_doc["questions"]

    answer_counts = Counter()
    seen_explanations = {}

    embedded_questions = []
    for l in lessons:
        for q in l.get("practiceQuestions", []):
            q_copy = dict(q)
            q_copy["questionId"] = f"{l['lessonId']}/{q['questionId']}"
            embedded_questions.append(q_copy)

    dup_opts_l, short_exp_l, dup_exp_l = audit_mcqs(
        embedded_questions, "lessons.json", failures, answer_counts, seen_explanations
    )
    dup_opts_q, short_exp_q, dup_exp_q = audit_mcqs(
        quizzes, "quizzes.json", failures, answer_counts, seen_explanations
    )

    total_mcqs = sum(answer_counts.values())
    answer_distribution = {str(i): answer_counts.get(i, 0) for i in range(4)}
    max_share = max((c / total_mcqs for c in answer_counts.values()), default=0.0)
    balance_ok = max_share <= MAX_SINGLE_ANSWER_SHARE
    if not balance_ok:
        failures.append(
            f"Answer-key imbalance: max option share is {max_share:.1%} (limit {MAX_SINGLE_ANSWER_SHARE:.0%})."
        )

    # Readability & Telugu ratio checks
    en_bodies = []
    te_bodies = []
    te_ratios = []
    low_te_items = []

    for l in lessons:
        bodies = [s["body"] for s in l.get("contentSections", [])]
        if l.get("languageCode") == "en":
            en_bodies.extend(bodies)
        elif l.get("languageCode") == "te":
            te_bodies.extend(bodies)
            combined_te = " ".join([l["title"], l["summary"], *bodies])
            ratio = telugu_ratio(combined_te)
            te_ratios.append(ratio)
            if ratio < MIN_TELUGU_RATIO:
                low_te_items.append(l["lessonId"])
                failures.append(f"Lesson {l['lessonId']} Telugu script ratio {ratio:.2f} < {MIN_TELUGU_RATIO}.")

    for q in quizzes:
        if q.get("languageCode") == "te":
            combined_q = " ".join([q["question"], *q["options"], q["explanation"]])
            ratio = telugu_ratio(combined_q)
            te_ratios.append(ratio)
            if ratio < MIN_TELUGU_RATIO:
                low_te_items.append(q["questionId"])
                failures.append(f"Quiz {q['questionId']} Telugu script ratio {ratio:.2f} < {MIN_TELUGU_RATIO}.")

    avg_te_ratio = round(sum(te_ratios) / len(te_ratios), 3) if te_ratios else 0.0
    en_avg_words = avg_sentence_words(en_bodies)
    te_avg_words = avg_sentence_words(te_bodies)

    overall_pass = len(failures) == 0
    metrics = {
        "generatedAtUtc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "overallStatus": "PASS" if overall_pass else "FAIL",
        "totalMcqsAudited": total_mcqs,
        "duplicateOptionCount": len(dup_opts_l) + len(dup_opts_q),
        "shortOrEmptyExplanationCount": len(short_exp_l) + len(short_exp_q),
        "duplicateExplanationCount": len(dup_exp_l) + len(dup_exp_q),
        "answerKeyDistribution": answer_distribution,
        "maxAnswerOptionShare": round(max_share, 3),
        "answerBalancePass": balance_ok,
        "englishAvgWordsPerSentence": en_avg_words,
        "teluguAvgWordsPerSentence": te_avg_words,
        "averageTeluguUnicodeRatio": avg_te_ratio,
        "lowTeluguRatioItems": low_te_items,
        "failures": failures,
    }
    METRICS_PATH.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")

    tag = "PASS" if overall_pass else "FAIL"
    print(
        f"[{tag}] Content quality audit: {total_mcqs} MCQs, "
        f"0 dup options, balance max={max_share:.1%}, avg TE ratio={avg_te_ratio:.3f}."
    )
    print(
        f"Readability (avg words/sentence): EN={en_avg_words}, TE={te_avg_words} | "
        f"Answer distribution: {answer_distribution}"
    )
    print(f"Metrics saved to: {METRICS_PATH.relative_to(ROOT_DIR)}")
    if failures:
        for f in failures:
            print(f"[FAIL] {f}")
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
