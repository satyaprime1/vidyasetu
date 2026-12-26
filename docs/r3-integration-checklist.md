# VidyaSetu – Round 3 Integration & Demo Checklist

| Metadata | Details |
| :--- | :--- |
| **Phase** | Round 3 (2:00 AM – 4:00 AM IST) |
| **QA Owner** | Sai Harshini Eemani |
| **Target Integrations** | Charan's Lesson APIs & Nihitha's Lesson UI / Telugu Rendering |

---

## 1. Backend Verification Checklist (Charan: `GET /api/lessons` & `GET /api/lessons/:id`)

- [ ] `GET /api/lessons` returns HTTP `200` with JSON matching `sample_data/lessons.json` (`10` lessons: 5 English + 5 Telugu).
- [ ] `GET /api/lessons?language=te` (or `languageCode=te`) filters cleanly to the 5 Telugu lessons without corrupting UTF-8 encoding.
- [ ] `GET /api/lessons?search=photosynthesis` and Telugu search `కిరణజన్య` return matching lessons case-insensitively.
- [ ] `GET /api/lessons/SCI-G8-EN-001` returns HTTP `200` with all required fields (`contentSections`, `keyConcepts`, `realLifeExamples`, `summary`, `practiceQuestions`).
- [ ] `GET /api/lessons/SCI-G8-TE-001` returns HTTP `200` with intact Telugu Unicode (`Content-Type: application/json; charset=utf-8`).
- [ ] `GET /api/lessons/INVALID-999` returns HTTP `404` with structured error JSON (no unhandled Flask `500` traceback).
- [ ] CORS headers allow requests from the local Vite dev/preview origin without errors.

---

## 2. Frontend Verification Checklist (Nihitha: Listing, Reader, Search & Telugu Rendering)

- [ ] **Lesson Listing:** All 10 lessons appear in the Vault; `contentNotice` illustrative disclaimer is visible.
- [ ] **Search & Filters:** Typing `"linear"` or `"నీటి"` filters lesson cards immediately; clearing search restores all cards.
- [ ] **Lesson Reader:** Selecting a card opens `contentSections`, `keyConcepts`, `realLifeExamples`, `summary`, and `practiceQuestions` cleanly.
- [ ] **Telugu Rendering (Mobile `360px` & Desktop `1280px`):** Telugu headings, conjuncts, and chemical subscripts (`CO₂`, `H₂O`, `C₆H₁₂O₆`) render legibly with `line-height >= 1.6` and zero horizontal overflow.
- [ ] **Offline Continuity:** After loading once, toggling DevTools Offline still allows opening lessons and grading quizzes from IndexedDB.

---

## 3. Round 3 Defect Logging Table

| Bug ID | Component | Steps | Expected | Actual | Severity | Owner | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `BUG-R3-001` | *(Ready for logging)* | — | — | — | — | — | Open |
