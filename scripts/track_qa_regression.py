"""QA Regression Baseline Diff Tracker (Python stdlib only)."""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SUMMARY_PATH = ROOT_DIR / "docs" / "qa-summary.json"
BASELINE_PATH = ROOT_DIR / "docs" / "qa-baseline.json"
DIFF_MD_PATH = ROOT_DIR / "docs" / "qa-regression-diff.md"

CORE_BUDGET_BYTES = 500 * 1024


def compare_summary_to_baseline(baseline, current):
    """Compare current qa-summary.json against baseline and flag regressions."""
    rows = []
    regressed = False

    def add_metric(name, base_val, cur_val, status):
        nonlocal regressed
        if status == "REGRESSED":
            regressed = True
        rows.append({"metric": name, "baseline": base_val, "current": cur_val, "status": status})

    b_pass = baseline.get("checksPassed", 0)
    c_pass = current.get("checksPassed", 0)
    add_metric(
        "Passing Checks",
        b_pass,
        c_pass,
        "IMPROVED" if c_pass > b_pass else ("UNCHANGED" if c_pass == b_pass else "REGRESSED"),
    )

    b_fail = baseline.get("checksFailed", 0)
    c_fail = current.get("checksFailed", 0)
    add_metric(
        "Failed Checks",
        b_fail,
        c_fail,
        "IMPROVED" if c_fail < b_fail else ("UNCHANGED" if c_fail == b_fail else "REGRESSED"),
    )

    b_m = baseline.get("sampleDataMetrics", {})
    c_m = current.get("sampleDataMetrics", {})

    b_bytes = b_m.get("coreBundleBytes", 0)
    c_bytes = c_m.get("coreBundleBytes", 0)
    if c_bytes > CORE_BUDGET_BYTES:
        b_status = "REGRESSED"
    elif c_bytes < b_bytes:
        b_status = "IMPROVED"
    elif c_bytes == b_bytes:
        b_status = "UNCHANGED"
    else:
        b_status = "UNCHANGED"
    add_metric("Core Bundle (bytes, <=500KB)", b_bytes, c_bytes, b_status)

    b_te = b_m.get("teluguUnicodeVerified", True)
    c_te = c_m.get("teluguUnicodeVerified", True)
    add_metric(
        "Telugu Unicode Verified",
        b_te,
        c_te,
        "REGRESSED" if (b_te and not c_te) else "UNCHANGED",
    )

    b_url = b_m.get("externalUrlsFound", 0)
    c_url = c_m.get("externalUrlsFound", 0)
    add_metric(
        "External URLs Found",
        b_url,
        c_url,
        "REGRESSED" if c_url > b_url else ("IMPROVED" if c_url < b_url else "UNCHANGED"),
    )

    return (not regressed), rows


def run_regression_check():
    current = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    baseline_created = False
    if not BASELINE_PATH.exists():
        BASELINE_PATH.write_text(json.dumps(current, indent=2) + "\n", encoding="utf-8")
        baseline = current
        baseline_created = True
    else:
        baseline = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))

    ok, rows = compare_summary_to_baseline(baseline, current)
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    table_rows = "\n".join(
        f"| {r['metric']} | `{r['baseline']}` | `{r['current']}` | **{r['status']}** |"
        for r in rows
    )
    md = f"""# VidyaSetu – QA Regression Baseline Diff

- **Generated (UTC):** `{ts}`
- **Overall Result:** `{'PASS (No Regressions)' if ok else 'FAIL (Regression Detected)'}`
- **Baseline State:** `{'Created initial baseline' if baseline_created else 'Compared against docs/qa-baseline.json'}`

| Metric | Baseline | Current | Status |
| :--- | :--- | :--- | :--- |
{table_rows}
"""
    DIFF_MD_PATH.write_text(md, encoding="utf-8")
    return ok, rows, baseline_created


def main():
    ok, rows, created = run_regression_check()
    tag = "PASS" if ok else "FAIL"
    print(f"[{tag}] QA regression tracker ({'baseline created' if created else 'compared vs baseline'}): {len(rows)} metrics checked.")
    print(f"Diff report: {DIFF_MD_PATH.relative_to(ROOT_DIR)}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
