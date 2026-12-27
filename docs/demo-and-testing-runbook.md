# VidyaSetu – Judge Demo & QA Runbook

Use this 1-page runbook during live judging and pre-demo verification.

## 1. Live Demo Checklist (Offline-First Story)
1. **Online Load:** Open VidyaSetu with Wi-Fi on; show bilingual Class 8 lessons (`5` English + `5` Telugu) cached into IndexedDB (`156.32 KB` core bundle vs. `500 KB` budget).
2. **Go Offline (Airplane Mode):** Disable Wi-Fi / enable DevTools Offline. Reload the app to prove the Service Worker serves the UI shell and lessons offline.
3. **Study & Quiz Offline:** Open a Telugu lesson (`SCI-G8-TE-001`), verify crisp Telugu Unicode rendering (`CO₂`, `H₂O`), save a study note, and submit a practice quiz (graded locally with explanations).
4. **Reconnect Online:** Re-enable Wi-Fi and trigger sync. Verify queued events upload cleanly without duplicating progress on rapid/repeated sync clicks.
5. **Show Learning Insights:** Display completion percentage, per-topic quiz accuracy, and weak-topic revision flags.

## 2. Fallback Plan If Live Wi-Fi or AI API Fails
- **Wi-Fi Drops:** Lean into it—core Vault, Quizzes, Flashcards, and Insights work 100% offline.
- **AI Assistant Timeout / `503`:** Show the graceful offline fallback message pointing to cached **Key Concepts**, **Summary**, and **Quiz Explanations**.
- **Backup Visual Artifacts (Always Work Offline via `file://`):**
  - [docs/qa-dashboard.html](file:///c:/Users/nagac/Downloads/Vidyasetu/docs/qa-dashboard.html) — Live QA metrics & low-bandwidth audit
  - [docs/content-preview.html](file:///c:/Users/nagac/Downloads/Vidyasetu/docs/content-preview.html) — Interactive EN/TE lesson & MCQ previewer
  - [docs/study-packet.html](file:///c:/Users/nagac/Downloads/Vidyasetu/docs/study-packet.html) — Bilingual flip-cards & printable summary sheets
  - [docs/e2e-simulation-report.md](file:///c:/Users/nagac/Downloads/Vidyasetu/docs/e2e-simulation-report.md) — End-to-end offline-to-online sync simulation proof

## 3. One-Command QA Verification
```powershell
python -B scripts/run_qa_checks.py
```
Runs all **4 validators**, the full **unittest suite**, the **E2E student journey simulation**, and refreshes every report, dashboard, previewer, and study packet.
