# VidyaSetu – Bug Report Template

Use this template when logging defects discovered during manual or automated QA testing.

---

## Bug Report

- **Bug ID:** `BUG-XXX`
- **Title:** `<Short, specific summary of the issue>`
- **Severity:** `Blocker` | `Critical` | `Major` | `Minor`
- **Module:** `Offline Vault` | `Local Progress` | `Sync Engine` | `AI Assistant` | `Insights` | `Data/Schema`
- **Assigned Owner:** `Satya` | `Charan` | `Nihitha` | `Harshini`
- **Reported By:** `Sai Harshini Eemani`
- **Related Test Case:** `TC-XXX`

### Environment & Network State
- **Network State:** `Online` | `Offline` | `Flaky` | `Airplane Mode`
- **Device / Browser:** `<e.g., Android 13 Chrome 120 / Windows 11 Edge>`
- **Viewport Size:** `<e.g., 360x800 mobile / 1280x720 desktop>`
- **Language Mode:** `English (en)` | `Telugu (te)`

### Preconditions
1. `<Initial state before reproducing>`

### Steps to Reproduce
1. `<Step 1>`
2. `<Step 2>`
3. `<Step 3>`

### Expected Result
- `<Expected behavior per docs/requirements.md and docs/qa-test-matrix.md>`

### Actual Result
- `<Observed behavior>`

### Console / Network Notes
- `<Console errors, HTTP status codes, Service Worker/IndexedDB errors, or redacted payload sample>`

---

### Severity Definitions
- **Blocker:** App crashes, offline progress is lost, or core demo flow cannot run.
- **Critical:** Sync duplicates/overwrites progress, Telugu text unreadable, or API key exposed.
- **Major:** Feature partially broken or filter/UI state fails with a workaround.
- **Minor:** Cosmetic spacing, typo, or non-blocking polish issue.
