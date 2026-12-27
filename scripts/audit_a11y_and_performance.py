"""Automated Accessibility, Telugu Typography & Low-Bandwidth Performance Auditor (stdlib only)."""

import gzip
import json
import re
import sys
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT_DIR / "docs"
SAMPLE_DATA_DIR = ROOT_DIR / "sample_data"
METRICS_JSON_PATH = DOCS_DIR / "a11y-performance-metrics.json"
REPORT_MD_PATH = DOCS_DIR / "a11y-performance-report.md"

CORE_BUDGET_BYTES = 500 * 1024
EXTERNAL_URL_RE = re.compile(r"https?://", re.IGNORECASE)
TELUGU_UNICODE_RE = re.compile(r"[\u0C00-\u0C7F]")

# Network speeds in bytes/sec (decimal kbps/Mbps: bits / 8)
SPEEDS_BYTES_PER_SEC = {
    "slow2g_50kbps": 50_000 / 8,
    "regular3g_400kbps": 400_000 / 8,
    "fast4g_4mbps": 4_000_000 / 8,
}


def estimate_transfer_seconds(byte_size, bytes_per_sec):
    """Estimate download duration in seconds for a payload size and network speed."""
    if byte_size <= 0 or bytes_per_sec <= 0:
        return 0.0
    return round(byte_size / bytes_per_sec, 3)


def gzip_size_bytes(raw_bytes):
    """Compute deterministic gzip-compressed size in bytes."""
    return len(gzip.compress(raw_bytes, compresslevel=9, mtime=0))


class SimpleA11yParser(HTMLParser):
    """Lightweight HTML parser extracting accessibility and link attributes."""

    def __init__(self):
        super().__init__()
        self.has_html_lang = False
        self.has_viewport = False
        self.in_title = False
        self.title_text = ""
        self.h1_count = 0
        self.has_landmark = False
        self.has_inline_style = False
        self.in_button = False
        self.cur_button_has_aria = False
        self.cur_button_text = ""
        self.empty_buttons = 0
        self.unlabeled_controls = 0
        self.local_refs = []
        self.label_for_ids = set()

    def handle_starttag(self, tag, attrs):
        attr = {k.lower(): (v or "") for k, v in attrs}
        t = tag.lower()
        if t == "html" and attr.get("lang", "").strip():
            self.has_html_lang = True
        elif t == "meta" and attr.get("name", "").lower() == "viewport" and attr.get("content", "").strip():
            self.has_viewport = True
        elif t == "title":
            self.in_title = True
        elif t == "h1":
            self.h1_count += 1
        elif t in {"main", "header", "section"}:
            self.has_landmark = True
        elif t == "style":
            self.has_inline_style = True
        elif t == "label" and attr.get("for", "").strip():
            self.label_for_ids.add(attr["for"].strip())
        elif t == "button":
            self.in_button = True
            self.cur_button_has_aria = bool(attr.get("aria-label", "").strip())
            self.cur_button_text = ""
        elif t in {"input", "select"}:
            cid = attr.get("id", "").strip()
            has_label = bool(
                attr.get("aria-label", "").strip()
                or attr.get("placeholder", "").strip()
                or (cid and cid in self.label_for_ids)
            )
            if not has_label:
                self.unlabeled_controls += 1
        elif t in {"a", "script", "link", "img"}:
            ref = attr.get("href") or attr.get("src") or ""
            ref = ref.strip()
            if ref and not ref.startswith(("#", "mailto:", "javascript:", "data:")) and not EXTERNAL_URL_RE.match(ref):
                self.local_refs.append(ref)

    def handle_endtag(self, tag):
        t = tag.lower()
        if t == "title":
            self.in_title = False
        elif t == "button" and self.in_button:
            if not self.cur_button_has_aria and not self.cur_button_text.strip():
                self.empty_buttons += 1
            self.in_button = False

    def handle_data(self, data):
        if self.in_title:
            self.title_text += data
        if self.in_button:
            self.cur_button_text += data


def audit_html_content(raw_html, filename, sibling_dir=DOCS_DIR):
    """Audit a single HTML string for accessibility, offline safety, and broken sibling links."""
    issues = []
    has_doctype = bool(re.search(r"<!doctype\s+html>", raw_html, re.IGNORECASE))
    if not has_doctype:
        issues.append(f"{filename}: missing <!doctype html>.")

    parser = SimpleA11yParser()
    parser.feed(raw_html)

    if not parser.has_html_lang:
        issues.append(f"{filename}: missing <html lang='...'>.")
    if not parser.has_viewport:
        issues.append(f"{filename}: missing <meta name='viewport'>.")
    if not parser.title_text.strip():
        issues.append(f"{filename}: missing or empty <title>.")
    if parser.h1_count != 1:
        issues.append(f"{filename}: expected 1 <h1> heading, found {parser.h1_count}.")
    if not parser.has_landmark:
        issues.append(f"{filename}: missing semantic landmark (<main>/<header>/<section>).")
    if parser.empty_buttons > 0:
        issues.append(f"{filename}: found {parser.empty_buttons} button(s) without accessible label/text.")
    if parser.unlabeled_controls > 0:
        issues.append(f"{filename}: found {parser.unlabeled_controls} unlabeled input/select control(s).")
    if not parser.has_inline_style:
        issues.append(f"{filename}: missing inline <style>.")

    external_urls = EXTERNAL_URL_RE.findall(raw_html)
    if external_urls:
        issues.append(f"{filename}: found {len(external_urls)} external URL(s).")

    broken_links = []
    for ref in parser.local_refs:
        target = ref.split("#", 1)[0].split("?", 1)[0]
        if target and not (sibling_dir / target).exists():
            broken_links.append(target)
            issues.append(f"{filename}: broken local reference '{target}'.")

    has_telugu = bool(TELUGU_UNICODE_RE.search(raw_html))
    has_font_fallback = "sans-serif" in raw_html.lower()
    if not has_font_fallback:
        issues.append(f"{filename}: missing sans-serif font fallback rule.")

    return {
        "file": filename,
        "status": "PASS" if not issues else "FAIL",
        "hasDoctype": has_doctype,
        "hasHtmlLang": parser.has_html_lang,
        "hasViewport": parser.has_viewport,
        "hasTitle": bool(parser.title_text.strip()),
        "h1Count": parser.h1_count,
        "emptyButtons": parser.empty_buttons,
        "unlabeledControls": parser.unlabeled_controls,
        "externalUrlCount": len(external_urls),
        "brokenLocalLinks": broken_links,
        "hasTeluguUnicode": has_telugu,
        "hasFontFallback": has_font_fallback,
        "issues": issues,
    }


def benchmark_file(path: Path, rel_label: str):
    """Compute raw bytes, gzip bytes, savings %, and 2G/3G/4G download estimates."""
    raw_bytes = path.read_bytes()
    raw_len = len(raw_bytes)
    gz_len = gzip_size_bytes(raw_bytes)
    savings_pct = round(((raw_len - gz_len) / raw_len) * 100.0, 1) if raw_len > 0 else 0.0
    return {
        "file": rel_label,
        "rawBytes": raw_len,
        "rawKB": round(raw_len / 1024, 2),
        "gzipBytes": gz_len,
        "gzipKB": round(gz_len / 1024, 2),
        "gzipSavingsPct": savings_pct,
        "slow2gSec": estimate_transfer_seconds(gz_len, SPEEDS_BYTES_PER_SEC["slow2g_50kbps"]),
        "regular3gSec": estimate_transfer_seconds(gz_len, SPEEDS_BYTES_PER_SEC["regular3g_400kbps"]),
        "fast4gSec": estimate_transfer_seconds(gz_len, SPEEDS_BYTES_PER_SEC["fast4g_4mbps"]),
    }


def run_audit():
    html_files = sorted(DOCS_DIR.glob("*.html"))
    json_files = sorted(SAMPLE_DATA_DIR.glob("*.json"))

    html_audits = []
    perf_rows = []
    failures = []

    for hf in html_files:
        raw_html = hf.read_text(encoding="utf-8")
        res = audit_html_content(raw_html, hf.name, sibling_dir=DOCS_DIR)
        html_audits.append(res)
        failures.extend(res["issues"])
        perf_rows.append(benchmark_file(hf, f"docs/{hf.name}"))

    core_raw = 0
    core_gz = 0
    for jf in json_files:
        bench = benchmark_file(jf, f"sample_data/{jf.name}")
        perf_rows.append(bench)
        if jf.name in {"lessons.json", "quizzes.json"}:
            core_raw += bench["rawBytes"]
            core_gz += bench["gzipBytes"]

    within_budget = core_raw <= CORE_BUDGET_BYTES
    if not within_budget:
        failures.append(f"Core bundle {core_raw} bytes exceeds {CORE_BUDGET_BYTES} byte budget.")

    overall_pass = len(failures) == 0
    metrics = {
        "generatedAtUtc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "overallStatus": "PASS" if overall_pass else "FAIL",
        "htmlFilesAudited": len(html_audits),
        "jsonFilesBenchmarked": len(json_files),
        "coreBundleRawBytes": core_raw,
        "coreBundleRawKB": round(core_raw / 1024, 2),
        "coreBundleGzipBytes": core_gz,
        "coreBundleGzipKB": round(core_gz / 1024, 2),
        "coreBundleGzipSavingsPct": round(((core_raw - core_gz) / core_raw) * 100.0, 1) if core_raw else 0.0,
        "coreBundleSlow2gSec": estimate_transfer_seconds(core_gz, SPEEDS_BYTES_PER_SEC["slow2g_50kbps"]),
        "coreBundleRegular3gSec": estimate_transfer_seconds(core_gz, SPEEDS_BYTES_PER_SEC["regular3g_400kbps"]),
        "coreBundleFast4gSec": estimate_transfer_seconds(core_gz, SPEEDS_BYTES_PER_SEC["fast4g_4mbps"]),
        "withinBudget": within_budget,
        "htmlAudits": html_audits,
        "performance": perf_rows,
        "failures": failures,
    }

    METRICS_JSON_PATH.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")

    a11y_rows = "\n".join(
        f"| `docs/{a['file']}` | {a['status']} | {a['h1Count']} | {a['emptyButtons']} | {a['unlabeledControls']} | {a['externalUrlCount']} | {'Yes' if a['hasTeluguUnicode'] else '—'} |"
        for a in html_audits
    )
    bw_rows = "\n".join(
        f"| `{p['file']}` | {p['rawKB']:.2f} KB | {p['gzipKB']:.2f} KB | {p['gzipSavingsPct']:.1f}% | {p['slow2gSec']:.2f}s | {p['regular3gSec']:.2f}s | {p['fast4gSec']:.3f}s |"
        for p in perf_rows
    )

    md = f"""# VidyaSetu – Accessibility, Telugu Typography & Low-Bandwidth Performance Report

- **Generated (UTC):** `{metrics['generatedAtUtc']}`
- **Overall Status:** `{metrics['overallStatus']}` (`{len(html_audits)}` HTML files audited, `{len(json_files)}` JSON files benchmarked)
- **Core Learning Bundle (`lessons.json` + `quizzes.json`):** `{metrics['coreBundleRawKB']:.2f} KB` raw → **`{metrics['coreBundleGzipKB']:.2f} KB` gzipped** (`{metrics['coreBundleGzipSavingsPct']:.1f}%` savings)
- **Core Bundle Estimated Download Time (gzipped):** Slow 2G (`50 kbps`): **`{metrics['coreBundleSlow2gSec']:.2f}s`** | Regular 3G (`400 kbps`): **`{metrics['coreBundleRegular3gSec']:.2f}s`** | Fast 4G (`4 Mbps`): **`{metrics['coreBundleFast4gSec']:.3f}s`**

## 1. Accessibility & Offline Safety Audit (`docs/*.html`)

| File | Status | `<h1>` | Empty Buttons | Unlabeled Inputs | External URLs | Telugu Script |
| :--- | :--- | ---: | ---: | ---: | ---: | :--- |
{a11y_rows}

## 2. Gzip Compression & 2G/3G/4G Load-Time Benchmark

| File | Raw | Gzip | Savings | Slow 2G (50 kbps) | Regular 3G (400 kbps) | Fast 4G (4 Mbps) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
{bw_rows}
"""
    REPORT_MD_PATH.write_text(md, encoding="utf-8")
    return metrics


def main():
    m = run_audit()
    tag = m["overallStatus"]
    print(
        f"[{tag}] A11y & Perf audit: {m['htmlFilesAudited']} HTML files, {m['jsonFilesBenchmarked']} JSON files | "
        f"core={m['coreBundleRawKB']:.2f} KB raw / {m['coreBundleGzipKB']:.2f} KB gz "
        f"(2G={m['coreBundleSlow2gSec']:.2f}s, 3G={m['coreBundleRegular3gSec']:.2f}s)."
    )
    print(f"JSON: {METRICS_JSON_PATH.relative_to(ROOT_DIR)} | MD: {REPORT_MD_PATH.relative_to(ROOT_DIR)}")
    if m["failures"]:
        for f in m["failures"]:
            print(f"[FAIL] {f}")
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
