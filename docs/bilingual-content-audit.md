# VidyaSetu – Bilingual Educational Research & Accuracy Audit

| Metadata | Details |
| :--- | :--- |
| **Auditor** | Sai Harshini Eemani |
| **Assets Audited** | `sample_data/lessons.json` (10 lessons), `sample_data/quizzes.json` (24 questions) |
| **Content Notice** | **All materials are illustrative hackathon sample content, NOT official textbook material.** |

---

## 1. Accuracy Check of Class 8 Concepts (English & Telugu)

| Topic Pair | Lesson IDs | Scientific / Mathematical Accuracy | Bilingual Consistency |
| :--- | :--- | :--- | :--- |
| **Photosynthesis (Basic)** | `SCI-G8-EN-001` / `SCI-G8-TE-001` | Balanced equation (`6CO₂ + 6H₂O → C₆H₁₂O₆ + 6O₂`), roles of chlorophyll, stomata, xylem, and glucose/starch storage are accurate. Correctly notes that plants also respire day and night. | High. All 4 sections, 6 key concepts, 2 real-life examples, and 3 MCQs match across English and Telugu. |
| **Photosynthesis & Plant Nutrition (Advanced)** | `SCI-G8-EN-002` / `SCI-G8-TE-002` | Accurately distinguishes light-dependent vs. light-independent stages, limiting factors (light, CO₂, temperature), phloem transport, magnesium/nitrogen roles, and Cuscuta/pitcher plant/Rhizobium nutrition. | High. Technical terms like `పోషక నాళాలు (Phloem)` and `రైజోబియం (Rhizobium)` are paired consistently. |
| **Human Body and Nutrition** | `SCI-G8-EN-003` / `SCI-G8-TE-003` | Covers nutrient classes, mouth/stomach/small-intestine villi/large-intestine digestion, and deficiency diseases (anemia, goiter, scurvy, rickets) accurately at Class 8 level. | High. Medical/biological terms (`చూషకాలు (Villi)`, `రక్తహీనత (Anemia)`) are accurate in Telugu Unicode. |
| **Linear Equations** | `MATH-G8-EN-001` / `MATH-G8-TE-001` | Accurately distinguishes expressions from equations, demonstrates balancing/transposition, solves equations with variables on both sides, and verifies `LHS = RHS`. All worked steps (`3x - 5 = 16 -> x = 7`, `5x + 2 = 3x + 12 -> x = 5`, rectangle perimeter `w = 7, l = 11`) are mathematically verified. | High. `పక్షాంతరం (Transposition)` and `సరిచూపు (Verification)` match standard Telugu math terminology. |
| **Water Conservation** | `EVS-G8-EN-001` / `EVS-G8-TE-001` | Accurately explains freshwater scarcity (~97% ocean, <1% accessible), water table depletion, rooftop recharge pits, check dams, and drip irrigation. | High. Terms like `బిందు సేద్యం (Drip Irrigation)` and `ఇంకుడు గుంత (Recharge Pit)` are natural and accurate. |

### Terminology & Script Findings
- **Telugu Unicode Verification:** Automated checks confirmed Telugu Unicode (`U+0C00`–`U+0C7F`) across all Telugu lessons and Telugu quiz items (`sample_data/lessons.json` and `sample_data/quizzes.json`), with zero Telugu script leakage into English records.
- **Minor Observations for Frontend Rendering:**
  - Lessons and quizzes use Unicode subscripts (`CO₂`, `H₂O`, `C₆H₁₂O₆`, `O₂`) and superscripts (`x²`) plus the Rupee symbol (`₹`). Target Android/desktop browsers should be tested with a Telugu-capable font stack (e.g., `Noto Sans Telugu` or system Telugu font) so conjuncts and subscripts do not clip.
  - Because `sample_data/lessons.json` uses bilingual parentheticals in Telugu (e.g., `పత్రహరితం (Chlorophyll)`), screen readers with `lang="te"` should be tested to confirm smooth pronunciation.

---

## 2. Readability & Age-Appropriateness Review (Class 8)

- **Sentence Complexity:** Explanations use short, direct sentences (12–22 words on average) suitable for 13–14-year-old learners.
- **Scaffolding:** Every lesson follows a predictable rhythm: *Objectives -> 4 Structured Sections with Key Points -> Key Concepts Glossary -> Real-Life Examples -> Summary -> 3 Practice MCQs*.
- **Cultural & Regional Relevance:** Examples reference familiar contexts—ragi/rice/dal meals, groundnut crop rotation, rooftop rainwater feeding handpump recharge pits, and ₹10–₹70 notebook purchases.

---

## 3. Low-Bandwidth Payload Audit

| File | Size (Bytes) | Size (KB) | External Dependencies | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| `sample_data/lessons.json` | 125,867 | 122.92 KB | `0` URLs / `0` images / `0` fonts | 10 Class 8 lessons (5 EN + 5 TE) |
| `sample_data/quizzes.json` | 31,280 | 30.55 KB | `0` URLs / `0` images / `0` fonts | 24 bilingual practice MCQs |
| `sample_data/qa_sync_fixtures.json` | 4,575 | 4.47 KB | `0` URLs | Non-production QA sync test fixtures |
| **Total (`sample_data/`)** | **161,722** | **157.93 KB** | **None (100% Offline)** | **Entire educational + QA dataset** |

### Low-Bandwidth Formatting Recommendations
1. **Zero External Media Dependencies:** Current JSON bundles contain **0 external URLs** and **0 binary images**; the entire 10-lesson + 24-question educational payload (`lessons.json` + `quizzes.json`) is `157,147` bytes (`153.46 KB`), downloading in under 1 second even on a 2G/3G connection.
2. **Short Paragraph & Bullet Chunking:** Each `contentSections[]` item pairs a 3–5 sentence `body` with 3 concise `keyPoints`, reducing cognitive load on `360px` mobile screens.
3. **Offline-First Text Math & Chemistry:** Using Unicode subscripts (`CO₂`, `H₂O`, `C₆H₁₂O₆`) and plain ASCII algebra (`2(2w + 4) = 36`) avoids shipping heavy LaTeX/MathJax libraries over slow networks.
4. **Illustrative Content Notice:** Both bundles carry `isIllustrativeSample: true` and `contentNotice` fields so the UI always displays that these are illustrative hackathon samples rather than official textbook material.
