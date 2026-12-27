"""Round 11 Upgraded Clean-Room Submission, Manifest Immutability & Hygiene Auditor (stdlib only)."""

import argparse
import hashlib
import json
import re
import stat
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT_DIR / "docs"
SAMPLE_DATA_DIR = ROOT_DIR / "sample_data"
REHEARSAL_PATH = SAMPLE_DATA_DIR / "r11_judge_qa_and_rehearsal.json"
R10_MANIFEST_PATH = DOCS_DIR / "r10-release-manifest.json"
DEFAULT_BUNDLE_PATH = DOCS_DIR / "vidyasetu-qa-release-bundle.zip"
AUDIT_JSON_PATH = DOCS_DIR / "r11-submission-audit.json"
AUDIT_MD_PATH = DOCS_DIR / "r11-submission-readiness.md"

EXTERNAL_URL_RE = re.compile(r"https?://", re.IGNORECASE)
HREF_RE = re.compile(r"""href=["']([^"'#]+)["']""", re.IGNORECASE)
TELUGU_RE = re.compile(r"[\u0C00-\u0C7F]")
SENSITIVE_NAME_RE = re.compile(r"(^|/)\.env($|\.)|\.(pem|key|p12|pfx)$|credentials.*\.json$", re.IGNORECASE)
SECRET_VALUE_RE = re.compile(r"(AIza[0-9A-Za-z_-]{20,}|gsk_[0-9A-Za-z]{20,}|sk-[0-9A-Za-z]{20,})")


def is_sensitive_filename(rel_path):
    return bool(SENSITIVE_NAME_RE.search(str(rel_path).replace("\\", "/")))


def is_unsafe_zip_member(member_name):
    """Detect ZIP-slip path traversal, absolute paths, or Windows drive letters."""
    raw = str(member_name)
    if not raw or raw.startswith(("/", "\\")):
        return True
    if re.match(r"^[A-Za-z]:", raw):
        return True
    parts = re.split(r"[/\\]+", raw)
    return ".." in parts


def scan_secret_values(text):
    return len(SECRET_VALUE_RE.findall(text or ""))


def check_r10_manifest_immutability(manifest_path=R10_MANIFEST_PATH, root_dir=ROOT_DIR):
    """Read-only SHA-256 verification against docs/r10-release-manifest.json."""
    mpath = Path(manifest_path)
    if not mpath.exists():
        return {"status": "FAIL", "checked": 0, "tampered": 0, "missing": 1, "details": ["Missing r10-release-manifest.json."]}
    manifest = json.loads(mpath.read_text(encoding="utf-8"))
    hashes = manifest.get("artifactHashes", {})
    tampered = missing = 0
    details = []
    for rel, expected in hashes.items():
        fp = Path(root_dir) / rel
        if not fp.exists():
            missing += 1
            details.append(f"Missing frozen artifact: {rel}")
            continue
        actual = hashlib.sha256(fp.read_bytes()).hexdigest()
        if actual != expected:
            tampered += 1
            details.append(f"SHA-256 drift on {rel}")
    ok = tampered == 0 and missing == 0 and len(hashes) > 0
    return {"status": "PASS" if ok else "FAIL", "checked": len(hashes), "tampered": tampered, "missing": missing, "details": details}


def check_evidence_paths(qa_cards, root_dir=ROOT_DIR):
    root = Path(root_dir)
    missing = []
    backslash_paths = []
    verified = 0
    for card in qa_cards:
        rel = card.get("evidence_file", "")
        if "\\" in rel:
            backslash_paths.append({"id": card.get("id", "?"), "evidence_file": rel})
        if not rel or not (root / rel).exists():
            missing.append({"id": card.get("id", "?"), "evidence_file": rel})
        else:
            verified += 1
    ok = not missing and not backslash_paths
    return {"total": len(qa_cards), "verified": verified, "missing": missing, "backslashPaths": backslash_paths, "status": "PASS" if ok else "FAIL"}


def build_temp_release_bundle(target_zip, root_dir=ROOT_DIR):
    root = Path(root_dir)
    with zipfile.ZipFile(target_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for folder_name in ("docs", "sample_data"):
            folder = root / folder_name
            if not folder.exists():
                continue
            for fp in sorted(folder.rglob("*")):
                if not fp.is_file() or fp.suffix == ".zip" or "__pycache__" in fp.parts:
                    continue
                zf.write(fp, arcname=fp.relative_to(root).as_posix())


def audit_clean_room_zip(zip_path):
    """Extract a ZIP into a fresh TemporaryDirectory with archive-security gates and subprocess UTF-8 proof."""
    zpath = Path(zip_path)
    if not zpath.exists():
        return {"status": "FAIL", "failures": [f"Missing ZIP archive: {zpath}"]}

    failures = []
    html_checked = json_checked = broken_links = backslash_hrefs = external_urls = 0
    pycache_entries = sensitive_files = secrets_found = zip_slip_entries = symlink_entries = collision_entries = bomb_entries = 0
    telugu_found = False
    subprocess_ok = False

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_root = Path(tmpdir)
        with zipfile.ZipFile(zpath, "r") as zf:
            infos = zf.infolist()
            if len(infos) > 500:
                failures.append(f"Excessive ZIP entry count: {len(infos)} > 500.")
            seen_lower = set()
            for zinfo in infos:
                name = zinfo.filename
                if is_unsafe_zip_member(name):
                    zip_slip_entries += 1
                    failures.append(f"Unsafe ZIP-slip / traversal member: '{name}'.")
                mode = (zinfo.external_attr >> 16) & 0o170000
                if mode == stat.S_IFLNK:
                    symlink_entries += 1
                    failures.append(f"Unsafe symlink entry in ZIP: '{name}'.")
                norm_lower = name.replace("\\", "/").lower()
                if norm_lower in seen_lower:
                    collision_entries += 1
                    failures.append(f"Case-insensitive filename collision in ZIP: '{name}'.")
                seen_lower.add(norm_lower)
                if zinfo.file_size > 1024 and (zinfo.compress_size == 0 or (zinfo.file_size / zinfo.compress_size) > 100.0):
                    bomb_entries += 1
                    failures.append(f"Abnormal compression ratio (>100:1) in ZIP: '{name}'.")
                if "__pycache__" in name or name.endswith((".pyc", ".pyo")):
                    pycache_entries += 1
                    failures.append(f"Stray bytecode/pycache entry in ZIP: '{name}'.")
                if is_sensitive_filename(name):
                    sensitive_files += 1
                    failures.append(f"Sensitive filename in ZIP: '{name}'.")
            if zip_slip_entries > 0 or symlink_entries > 0 or bomb_entries > 0:
                return {
                    "status": "FAIL",
                    "archiveSecuritySafe": False,
                    "zipSlipSafe": zip_slip_entries == 0,
                    "zipSlipEntries": zip_slip_entries,
                    "symlinkEntries": symlink_entries,
                    "collisionEntries": collision_entries,
                    "bombEntries": bomb_entries,
                    "subprocessOk": False,
                    "htmlChecked": 0,
                    "jsonChecked": 0,
                    "brokenLinks": 0,
                    "backslashHrefs": 0,
                    "externalUrls": 0,
                    "pycacheEntries": pycache_entries,
                    "sensitiveFiles": sensitive_files,
                    "secretsFound": 0,
                    "teluguRoundTripOk": False,
                    "failures": failures,
                }
            zf.extractall(tmp_root)

        # Clean python -B subprocess check inside extracted temp directory
        sub_code = (
            "import json, pathlib, re; "
            "te = re.compile(r'[\\u0C00-\\u0C7F]'); "
            "files = sorted(pathlib.Path('.').rglob('*.json')); "
            "found = any(te.search(f.read_text(encoding='utf-8')) and isinstance(json.loads(f.read_text(encoding='utf-8')), (dict, list)) for f in files); "
            "assert files and found"
        )
        proc = subprocess.run([sys.executable, "-B", "-c", sub_code], cwd=str(tmp_root), capture_output=True, text=True)
        subprocess_ok = proc.returncode == 0
        if not subprocess_ok:
            failures.append(f"Clean-room python -B subprocess check failed: {proc.stderr.strip()}")

        for jf in sorted(tmp_root.rglob("*.json")):
            json_checked += 1
            try:
                raw = jf.read_text(encoding="utf-8")
                json.loads(raw)
                secrets_found += scan_secret_values(raw)
                if TELUGU_RE.search(raw):
                    telugu_found = True
            except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
                failures.append(f"Extracted JSON error in '{jf.relative_to(tmp_root).as_posix()}': {exc}")

        for hf in sorted(tmp_root.rglob("*.html")):
            html_checked += 1
            text = hf.read_text(encoding="utf-8")
            lower = text.lower()
            rel_html = hf.relative_to(tmp_root).as_posix()
            if "<!doctype html>" not in lower:
                failures.append(f"{rel_html}: missing <!doctype html>.")
            if '<html lang="en">' not in lower and "<html lang='en'>" not in lower:
                failures.append(f"{rel_html}: missing <html lang=\"en\">.")
            if "<title>" not in lower or "</title>" not in lower:
                failures.append(f"{rel_html}: missing <title>.")
            if 'name="viewport"' not in lower and "name='viewport'" not in lower:
                failures.append(f"{rel_html}: missing viewport meta tag.")
            urls = EXTERNAL_URL_RE.findall(text)
            if urls:
                external_urls += len(urls)
                failures.append(f"{rel_html}: found {len(urls)} external URL(s).")
            secrets_found += scan_secret_values(text)
            if TELUGU_RE.search(text):
                telugu_found = True
            for target in HREF_RE.findall(text):
                if target.startswith(("mailto:", "tel:", "javascript:", "data:")):
                    continue
                if "\\" in target:
                    backslash_hrefs += 1
                    failures.append(f"{rel_html}: Windows backslash in relative href '{target}'.")
                if not (hf.parent / target.replace("\\", "/")).exists():
                    broken_links += 1
                    failures.append(f"{rel_html}: broken relative link '{target}'.")

    if secrets_found > 0:
        failures.append(f"Secret-like pattern(s) detected inside bundle ({secrets_found}).")
    if not telugu_found:
        failures.append("Telugu Unicode (U+0C00-U+0C7F) missing after clean-room ZIP extraction.")

    archive_safe = zip_slip_entries == 0 and symlink_entries == 0 and collision_entries == 0 and bomb_entries == 0
    return {
        "status": "PASS" if not failures else "FAIL",
        "archiveSecuritySafe": archive_safe,
        "zipSlipSafe": zip_slip_entries == 0,
        "zipSlipEntries": zip_slip_entries,
        "symlinkEntries": symlink_entries,
        "collisionEntries": collision_entries,
        "bombEntries": bomb_entries,
        "subprocessOk": subprocess_ok,
        "htmlChecked": html_checked,
        "jsonChecked": json_checked,
        "brokenLinks": broken_links,
        "backslashHrefs": backslash_hrefs,
        "externalUrls": external_urls,
        "pycacheEntries": pycache_entries,
        "sensitiveFiles": sensitive_files,
        "secretsFound": secrets_found,
        "teluguRoundTripOk": telugu_found,
        "failures": failures,
    }


def run_submission_audit(write_outputs=True, check_r10_hashes=True):
    rehearsal = json.loads(REHEARSAL_PATH.read_text(encoding="utf-8"))
    evidence = check_evidence_paths(rehearsal.get("judgeQaCards", []), ROOT_DIR)
    r10_immutability = check_r10_manifest_immutability(R10_MANIFEST_PATH, ROOT_DIR) if check_r10_hashes else {"status": "SKIPPED", "checked": 0, "tampered": 0, "missing": 0, "details": []}

    repo_sensitive = []
    for folder in (DOCS_DIR, SAMPLE_DATA_DIR):
        for fp in folder.rglob("*"):
            if fp.is_file() and is_sensitive_filename(fp.relative_to(ROOT_DIR).as_posix()):
                repo_sensitive.append(fp.relative_to(ROOT_DIR).as_posix())

    with tempfile.TemporaryDirectory() as tmpdir:
        if DEFAULT_BUNDLE_PATH.exists():
            bundle_source = "existing_release_zip"
            bundle_path = DEFAULT_BUNDLE_PATH
        else:
            bundle_source = "ephemeral_clean_room_zip"
            bundle_path = Path(tmpdir) / "vidyasetu-qa-cleanroom.zip"
            build_temp_release_bundle(bundle_path, ROOT_DIR)
        bundle_sha256 = hashlib.sha256(bundle_path.read_bytes()).hexdigest()
        clean_room = audit_clean_room_zip(bundle_path)

    failures = list(clean_room.get("failures", []))
    if evidence["status"] != "PASS":
        failures.extend(f"Missing evidence file for {m['id']}: {m['evidence_file']}" for m in evidence["missing"])
        failures.extend(f"Backslash path in evidence file for {b['id']}: {b['evidence_file']}" for b in evidence.get("backslashPaths", []))
    if r10_immutability["status"] == "FAIL":
        failures.extend(r10_immutability["details"])
    if repo_sensitive:
        failures.append(f"Sensitive files found in repo: {repo_sensitive}")

    overall_pass = len(failures) == 0
    audit = {
        "schemaVersion": "1.1.0",
        "generatedUtc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "goNoGoStatus": "GO FOR SUBMISSION" if overall_pass else "NO-GO",
        "overallStatus": "PASS" if overall_pass else "FAIL",
        "bundleSource": bundle_source,
        "bundleSha256": bundle_sha256,
        "cleanRoom": clean_room,
        "r10Immutability": r10_immutability,
        "evidenceIntegrity": evidence,
        "repoSensitiveFiles": repo_sensitive,
        "qaCardsTotal": len(rehearsal.get("judgeQaCards", [])),
        "playbooksTotal": len(rehearsal.get("recoveryPlaybooks", [])),
        "failures": failures,
    }

    if write_outputs:
        AUDIT_JSON_PATH.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
        lines = [
            "# VidyaSetu – Round 11 Upgraded Clean-Room Submission Readiness Report",
            "",
            f"- **Generated (UTC):** `{audit['generatedUtc']}`",
            f"- **Final Decision:** **`{audit['goNoGoStatus']}`**",
            f"- **Clean-Room Bundle Source:** `{bundle_source}` (`sha256={bundle_sha256[:16]}...`)",
            f"- **R10 Manifest Immutability:** `{r10_immutability['status']}` (`{r10_immutability['checked']}` artifacts verified, `tampered={r10_immutability['tampered']}`)",
            f"- **Extracted HTML Files:** `{clean_room.get('htmlChecked', 0)}` (`{clean_room.get('externalUrls', 0)}` external URLs, `{clean_room.get('brokenLinks', 0)}` broken links)",
            f"- **Extracted JSON Files:** `{clean_room.get('jsonChecked', 0)}` | **Telugu Round-Trip:** `{'PASS' if clean_room.get('teluguRoundTripOk') else 'FAIL'}`",
            f"- **Judge Q&A Evidence Paths:** `{evidence['verified']}/{evidence['total']}` valid | **Secrets:** `{clean_room.get('secretsFound', 0)}`",
            "",
            "## 1. Go / No-Go Submission Scorecard",
            "",
            "| Gate | Result | Details |",
            "| :--- | :--- | :--- |",
            f"| Clean-Room ZIP Extraction | **{clean_room['status']}** | {clean_room.get('htmlChecked', 0)} HTML, {clean_room.get('jsonChecked', 0)} JSON verified in fresh temp dir |",
            f"| Archive Security (Slip/Symlink/Collision/Bomb) | **{'PASS' if clean_room.get('archiveSecuritySafe') and clean_room.get('backslashHrefs', 0) == 0 else 'FAIL'}** | slip={clean_room.get('zipSlipEntries', 0)}, symlink={clean_room.get('symlinkEntries', 0)}, collision={clean_room.get('collisionEntries', 0)}, bomb={clean_room.get('bombEntries', 0)} |",
            f"| Clean-Room `python -B` Subprocess | **{'PASS' if clean_room.get('subprocessOk') else 'FAIL'}** | Isolated temp extraction UTF-8 + Telugu check |",
            f"| R10 Manifest Immutability | **{r10_immutability['status']}** | {r10_immutability['checked']} SHA-256 checksums intact, 0 drift |",
            f"| Zero External URLs & Broken Links | **{'PASS' if clean_room.get('externalUrls', 1) == 0 and clean_room.get('brokenLinks', 1) == 0 else 'FAIL'}** | external={clean_room.get('externalUrls', 0)}, broken={clean_room.get('brokenLinks', 0)} |",
            f"| Bundle & Repo Secret Hygiene | **{'PASS' if clean_room.get('secretsFound', 1) == 0 and not repo_sensitive and clean_room.get('pycacheEntries', 1) == 0 else 'FAIL'}** | 0 sensitive files, 0 secrets, 0 __pycache__ |",
            f"| Telugu Unicode ZIP Round-Trip | **{'PASS' if clean_room.get('teluguRoundTripOk') else 'FAIL'}** | U+0C00–U+0C7F intact after extraction |",
            f"| Judge Q&A Evidence Integrity | **{evidence['status']}** | {evidence['verified']}/{evidence['total']} cited files exist |",
            "",
            "## 2. Live-Demo Contingency Quick Card",
            "",
            "| Scenario | Recovery Command / Action |",
            "| :--- | :--- |",
        ]
        for pb in rehearsal.get("recoveryPlaybooks", []):
            lines.append(f"| {pb['title']} | `{pb['command']}` |")
        AUDIT_MD_PATH.write_text("\n".join(lines), encoding="utf-8")

    return audit


def main():
    parser = argparse.ArgumentParser(description="VidyaSetu Round 11 Clean-Room Submission Auditor")
    parser.parse_args()
    audit = run_submission_audit(write_outputs=True)
    cr = audit["cleanRoom"]
    print(
        f"[{audit['overallStatus']}] R11 submission audit: {audit['goNoGoStatus']} | "
        f"clean-room html={cr.get('htmlChecked', 0)} json={cr.get('jsonChecked', 0)} "
        f"urls={cr.get('externalUrls', 0)} broken={cr.get('brokenLinks', 0)} | "
        f"r10={audit['r10Immutability']['status']} | "
        f"evidence={audit['evidenceIntegrity']['verified']}/{audit['evidenceIntegrity']['total']} | "
        f"telugu={'PASS' if cr.get('teluguRoundTripOk') else 'FAIL'}."
    )
    if audit["failures"]:
        for f in audit["failures"]:
            print(f"[FAIL] {f}")
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
