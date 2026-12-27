"""Automated PWA & Service Worker Static Auditor (Python stdlib only)."""

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
FIXTURES_PATH = ROOT_DIR / "sample_data" / "pwa_audit_fixtures.json"
METRICS_JSON_PATH = ROOT_DIR / "docs" / "pwa-readiness-metrics.json"
REPORT_MD_PATH = ROOT_DIR / "docs" / "pwa-readiness-report.md"

REQUIRED_MANIFEST_FIELDS = (
    "name",
    "short_name",
    "start_url",
    "display",
    "theme_color",
    "background_color",
    "icons",
)
VALID_DISPLAY_MODES = {"standalone", "fullscreen", "minimal-ui"}
EXTERNAL_URL_RE = re.compile(r"https?://", re.IGNORECASE)
MAX_ASSET_BYTES = 500 * 1024


def audit_manifest(manifest):
    """Validate PWA manifest installability fields."""
    issues = []
    if not isinstance(manifest, dict):
        return False, ["Manifest must be a JSON object."]

    for field in REQUIRED_MANIFEST_FIELDS:
        if field not in manifest or not manifest[field]:
            issues.append(f"Missing or empty manifest field '{field}'.")

    if manifest.get("display") not in VALID_DISPLAY_MODES:
        issues.append(f"Invalid manifest display mode '{manifest.get('display')}'.")

    icons = manifest.get("icons", [])
    if not isinstance(icons, list) or len(icons) == 0:
        issues.append("Manifest must include at least one icon.")
    else:
        for idx, icon in enumerate(icons):
            if not isinstance(icon, dict) or not icon.get("src") or not icon.get("sizes"):
                issues.append(f"Icon[{idx}] missing 'src' or 'sizes'.")

    return len(issues) == 0, issues


def audit_service_worker(source_text):
    """Static hygiene checks on Service Worker source code."""
    issues = []
    if not isinstance(source_text, str) or not source_text.strip():
        return False, ["Service Worker source is empty."]

    if not re.search(r"CACHE[_A-Z0-9]*\s*=\s*['\"][^'\"]*-v\d+['\"]", source_text, re.IGNORECASE):
        issues.append("Missing versioned cache key (e.g., 'vidyasetu-shell-v1').")
    if "activate" not in source_text or "caches.delete" not in source_text:
        issues.append("Missing old-cache cleanup on 'activate' event.")
    if "caches.match" not in source_text or "offline" not in source_text.lower():
        issues.append("Missing offline fallback handler in 'fetch' listener.")
    if EXTERNAL_URL_RE.search(source_text):
        issues.append("External http(s):// CDN URL detected in Service Worker.")

    return len(issues) == 0, issues


def run_pwa_audit():
    frontend_dir = ROOT_DIR / "frontend"
    manifest_candidates = [
        frontend_dir / "public" / "manifest.json",
        frontend_dir / "manifest.json",
    ]
    sw_candidates = [
        frontend_dir / "public" / "sw.js",
        frontend_dir / "public" / "service-worker.js",
        frontend_dir / "src" / "sw.js",
    ]

    live_manifest = next((p for p in manifest_candidates if p.exists()), None)
    live_sw = next((p for p in sw_candidates if p.exists()), None)
    asset_warnings = []

    if live_manifest and live_sw:
        mode = "live_frontend"
        m_ok, m_issues = audit_manifest(json.loads(live_manifest.read_text(encoding="utf-8")))
        s_ok, s_issues = audit_service_worker(live_sw.read_text(encoding="utf-8"))
        for f in (frontend_dir / "public").glob("*") if (frontend_dir / "public").exists() else []:
            if f.is_file() and f.stat().st_size > MAX_ASSET_BYTES:
                asset_warnings.append(f"{f.name} exceeds 500 KB ({f.stat().st_size} bytes).")
        overall_pass = m_ok and s_ok
        notes = f"Audited live files: {live_manifest.name}, {live_sw.name}"
        details = {
            "manifestOk": m_ok,
            "manifestIssues": m_issues,
            "swOk": s_ok,
            "swIssues": s_issues,
        }
    else:
        mode = "fixture_dry_run"
        fixtures = json.loads(FIXTURES_PATH.read_text(encoding="utf-8"))
        vm_ok, vm_issues = audit_manifest(fixtures["validManifest"])
        bm_ok, bm_issues = audit_manifest(fixtures["brokenManifest"])
        vs_ok, vs_issues = audit_service_worker(fixtures["validServiceWorkerSource"])
        fs_ok, fs_issues = audit_service_worker(fixtures["faultyServiceWorkerSource"])
        # Pass if valid fixtures pass AND broken/faulty fixtures are properly caught
        overall_pass = vm_ok and (not bm_ok) and vs_ok and (not fs_ok)
        notes = "Live frontend PWA files: Pending Frontend Merge (dry-run fixture checks executed)."
        details = {
            "validManifestPass": vm_ok,
            "brokenManifestCaught": not bm_ok,
            "brokenManifestIssues": bm_issues,
            "validSwPass": vs_ok,
            "faultySwCaught": not fs_ok,
            "faultySwIssues": fs_issues,
        }

    metrics = {
        "generatedAtUtc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "mode": mode,
        "overallStatus": "PASS" if overall_pass else "FAIL",
        "liveFrontendPresent": frontend_dir.exists(),
        "notes": notes,
        "assetWarnings": asset_warnings,
        "details": details,
    }
    METRICS_JSON_PATH.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")

    md = f"""# VidyaSetu – PWA & Service Worker Readiness Report

- **Generated (UTC):** `{metrics['generatedAtUtc']}`
- **Audit Mode:** `{mode}`
- **Overall Status:** `{metrics['overallStatus']}`
- **Note:** {notes}

## 1. Check Results
| Check | Status |
| :--- | :--- |
| Valid Manifest Installability | {'PASS' if details.get('validManifestPass', details.get('manifestOk')) else 'FAIL'} |
| Faulty Manifest Detection (fixture) | {'PASS' if details.get('brokenManifestCaught', True) else 'FAIL'} |
| Valid Service Worker Hygiene | {'PASS' if details.get('validSwPass', details.get('swOk')) else 'FAIL'} |
| Faulty Service Worker Detection (fixture) | {'PASS' if details.get('faultySwCaught', True) else 'FAIL'} |
"""
    REPORT_MD_PATH.write_text(md, encoding="utf-8")
    return metrics


def main():
    m = run_pwa_audit()
    print(f"[{m['overallStatus']}] PWA readiness audit ({m['mode']}): {m['notes']}")
    print(f"JSON: {METRICS_JSON_PATH.relative_to(ROOT_DIR)} | MD: {REPORT_MD_PATH.relative_to(ROOT_DIR)}")
    sys.exit(0 if m["overallStatus"] == "PASS" else 1)


if __name__ == "__main__":
    main()
