# Round 11 Curriculum Intelligence Demo (Class 8 Science)

Real execution outputs from `CurriculumIntelligenceEngine.analyze()` and `compare_versions()` (`offline_mode=True`, `gemini_called=False`, `latency_ms=0.796`):

1. **Syllabus & Outcomes Extracted:** `LO-ELEC-1` (Applying, practical_required=True, page 10) and `LO-ELEC-2` (Understanding, page 11).
2. **Resource Mappings:** Mapped `PHY_ELEC` (lesson), `Q1` (question), and `ohms_law` (virtual lab) to `LO-ELEC-1`.
3. **Coverage Gap Classification:** `PARTIALLY_COVERED: 2` (`LO-ELEC-1` missing prerequisite `Electric Charge` lesson; `LO-ELEC-2` missing supporting lesson).
4. **Assessment Alignment Alert:** `LO-ELEC-1` flagged as `MEMORISATION_ONLY_GAP` (expects `Applying`, `Q1` tests `Remembering`).
5. **Multilingual Consistency:** `LO-ELEC-1` flagged `Expected Telugu script characters are missing.`
6. **Improvement Recommendations:** 3+ human-review-gated proposals (`human_review_required=True`, `auto_published=False`).
7. **Curriculum Version Diff (`v1` -> `v2`):** `added=1` (`LO-ELEC-3`), `removed=1` (`LO-ELEC-2`), `modified=1` (`LO-ELEC-1`), impacting `PHY_ELEC`, `Q1`, and `ohms_law`.
