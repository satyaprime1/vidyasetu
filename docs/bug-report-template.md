# VidyaSetu – Bug Report Template

Use this template when logging defects discovered during manual or automated QA testing.

---

## Bug Report

- **Bug ID:** `BUG-XXX`
- **Title:** `<Short, specific summary of the issue>`
- **Severity:** `Blocker` | `Critical` | `Major` | `Minor`
- **Module:** `Offline Vault` | `Local Progress` | `Sync Engine` | `AI Assistant` | `Insights` | `Data/Schema`
- **Assigned Owner:** `<Frontend / Backend / AI / QA>`
- **Reported By:** `Sai Harshini Eemani`
- **Related Test Case:** `TC-XXX` (if applicable)

### Environment & Network State
- **Network State:** `Online` | `Offline (Airplane/DevTools)` | `Flaky / Slow 3G`
- **Browser & OS:** `<e.g., Chrome 120 on Android 13 / Windows 11>`
- **Viewport Size:** `<e.g., 360x800 mobile / 1280x720 desktop>`
- **Language Mode:** `English (en)` | `Telugu (te)`

### Preconditions
1. `<State required before reproducing, e.g., Lesson SCI-G8-TE-001 cached in IndexedDB>`

### Reproduction Steps
1. `<Step 1>`
2. `<Step 2>`
3. `<Step 3>`

### Expected Behavior
- `<What should happen according to docs/requirements.md or docs/qa-test-matrix.md>`

### Actual Behavior
- `<What actually happened, including any visible UI error, HTTP status, or console error>`

### Evidence / Logs
- `<Screenshot path, terminal output, or sample payload (redact any secrets)>`

---

### Severity Definitions
- **Blocker:** App crashes, data is lost offline, or core demo flow cannot proceed.
- **Critical:** Sync duplicates/overwrites data, Telugu text unreadable, or security/API key exposure.
- **Major:** Feature works partially or has a broken filter/UI state with a workaround.
- **Minor:** Cosmetic alignment, typo, or non-blocking polish issue.
