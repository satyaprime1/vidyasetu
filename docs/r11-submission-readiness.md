# VidyaSetu – Round 11 Clean-Room Submission Readiness Report

- **Generated (UTC):** `2026-12-27T13:06:57Z`
- **Final Decision:** **`GO FOR SUBMISSION`**
- **Clean-Room Bundle Source:** `ephemeral_clean_room_zip` (`sha256=a23de4fc4d5f764e...`)
- **Extracted HTML Files:** `13` (`0` external URLs, `0` broken links)
- **Extracted JSON Files:** `32` | **Telugu Round-Trip:** `PASS`
- **Judge Q&A Evidence Paths:** `12/12` valid | **Sensitive Files:** `0`

## 1. Go / No-Go Submission Scorecard

| Gate | Result | Details |
| :--- | :--- | :--- |
| Clean-Room ZIP Extraction | **PASS** | 13 HTML, 32 JSON verified in fresh temp dir |
| Zero External URLs & Broken Links | **PASS** | external=0, broken=0 |
| Bundle & Repo Secret Hygiene | **PASS** | 0 sensitive files, 0 __pycache__ entries |
| Telugu Unicode ZIP Round-Trip | **PASS** | U+0C00–U+0C7F intact after extraction |
| Judge Q&A Evidence Integrity | **PASS** | 12/12 cited files exist |

## 2. Live-Demo Contingency Quick Card

| Scenario | Recovery Command / Action |
| :--- | :--- |
| Venue Wi-Fi Drops Completely | `python -B scripts/verify_r11_submission_ready.py` |
| Live Backend Port 5000 Unavailable | `python -B scripts/verify_r8_live_integration.py` |
| Projector Resolution Clips Tables | `python -B scripts/generate_r11_submission_sheet.py` |
| Accidental Browser Cache Clear | `python -B scripts/run_qa_checks.py` |
| Telugu Font Looks Blocky on Guest Laptop | `python -B scripts/validate_lessons.py` |
| Judge Asks for Raw Proof of Determinism | `python -B scripts/verify_r10_release_freeze.py --verify-manifest` |