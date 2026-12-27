"""Unit, integration, and benchmark tests for Round 11 Curriculum Intelligence (Phases 2-14)."""

from __future__ import annotations

import unittest

from ai.curriculum_intelligence import (
    CoverageRules,
    CurriculumIntelligenceEngine,
    analyze_assessment_alignment,
    analyze_curriculum_coverage_gaps,
    analyze_curriculum_version_diff,
    audit_multimodal_curriculum_consistency,
    generate_content_improvements,
    generate_controlled_curriculum_draft,
    map_outcomes_to_resources,
    parse_curriculum_document,
    run_curriculum_benchmark,
    run_multilingual_curriculum_benchmark,
    verify_bilingual_outcome_alignment,
)


class TestRound11CurriculumIntelligence(unittest.TestCase):
    def test_curriculum_extraction_plain_text_and_invalid_docs(self) -> None:
        # Invalid/unreadable documents
        self.assertFalse(parse_curriculum_document("")["ok"])
        self.assertFalse(parse_curriculum_document("... !!! ???")["ok"])
        self.assertFalse(parse_curriculum_document({"subject": "Science", "chapters": []})["ok"])

        raw_text = (
            "Class 8 Science Syllabus\n"
            "[Page 1]\n"
            "Chapter 1: Electricity\n"
            "1. Understand the relationship between electric current, voltage, and resistance.\n"
            "2. Perform a virtual circuit experiment using Ohm's Law.\n"
            "[Page 3]\n"
            "Chapter 1: Electricity\n"
            "Chapter 2: Force and Pressure\n"
            "1. Explain how force and area determine pressure.\n"
        )
        parsed = parse_curriculum_document(raw_text, source_name="class8_sci_pdf", version="v1")
        self.assertTrue(parsed["ok"])
        self.assertEqual(parsed["subject"], "Science")
        self.assertEqual(parsed["grade"], "Class 8")
        self.assertEqual(len(parsed["chapters"]), 2)
        self.assertEqual(len(parsed["learning_outcomes"]), 3)
        self.assertIn("Electricity", parsed["duplicate_sections"])
        self.assertTrue(any("Missing page numbers" in w for w in parsed["warnings"]))
        self.assertEqual(parsed["learning_outcomes"][0]["page_ref"], 1)

    def test_outcome_mapping_and_coverage_gap_classification(self) -> None:
        syllabus = {
            "subject": "Science",
            "grade": "Class 8",
            "chapters": [
                {
                    "chapter": "Electricity",
                    "page": 12,
                    "learning_outcomes": [
                        {
                            "outcome_id": "LO-E1",
                            "description": "Understand electric current and voltage relationship.",
                            "concepts": ["Electric Current", "Voltage"],
                            "expected_cognitive_level": "Applying",
                            "practical_required": True,
                        },
                        {
                            "outcome_id": "LO-E2",
                            "description": "Explain electrical resistance in conductors.",
                            "concepts": ["Resistance"],
                            "expected_cognitive_level": "Understanding",
                        },
                    ],
                }
            ],
        }
        parsed = parse_curriculum_document(syllabus, source_name="sci_v1")
        lessons = [
            {"id": "PHY_ELEC_1", "title": "Electric Current and Voltage", "concepts": ["Electric Current", "Voltage"]},
            {"id": "UNRELATED_BIO", "title": "Plant Cell Organelles", "concepts": ["Cell Structure"]},
        ]
        activities = [
            {"experiment_id": "ohms_law", "title": "Ohm's Law Lab", "concepts": ["Electric Current", "Voltage"]}
        ]
        questions = [
            {"id": "Q1", "question": "Define electric current.", "concepts": ["Electric Current"], "difficulty": "easy"},
        ]

        mapped = map_outcomes_to_resources(
            learning_outcomes=parsed["learning_outcomes"],
            lessons=lessons,
            activities=activities,
            questions=questions,
        )
        self.assertIn("LO-E2", mapped["missing_mappings"])
        self.assertEqual(mapped["unrelated_resources"][0]["resource_id"], "UNRELATED_BIO")

        cov = analyze_curriculum_coverage_gaps(
            learning_outcomes=parsed["learning_outcomes"],
            outcome_mappings=mapped["mappings"],
            rules=CoverageRules(min_lessons_per_outcome=1, min_questions_per_outcome=1),
        )
        statuses = {r["outcome_id"]: r["status"] for r in cov["outcome_reports"]}
        # LO-E1 lacks Electric Charge prerequisite lesson coverage -> PARTIALLY_COVERED
        self.assertEqual(statuses["LO-E1"], "PARTIALLY_COVERED")
        self.assertEqual(statuses["LO-E2"], "NOT_COVERED")

    def test_assessment_alignment_and_multimodal_consistency(self) -> None:
        outcomes = [
            {
                "outcome_id": "LO-E1",
                "description": "Calculate current using voltage and resistance.",
                "concepts": ["Electric Current", "Voltage", "Resistance"],
                "expected_cognitive_level": "Applying",
            }
        ]
        questions = [
            {"id": "Q1", "question": "Define electric current.", "concepts": ["Electric Current"], "difficulty": "easy", "marks": 1}
        ]
        mapped = map_outcomes_to_resources(learning_outcomes=outcomes, questions=questions)
        align = analyze_assessment_alignment(
            learning_outcomes=outcomes,
            outcome_mappings=mapped["mappings"],
            questions=questions,
        )
        self.assertEqual(align["outcome_alignments"][0]["alignment_status"], "MEMORISATION_ONLY_GAP")
        self.assertFalse(align["blueprint_fabricated"])

        # Multimodal consistency detects contradiction & Telugu error
        bad_pkg = {
            "outcome_id": "LO-CELL",
            "original_lesson": "Plant cells have cell walls. Animal cells only have a cell membrane.",
            "simplified_notes": "Animal cell has cell wall just like plant cells.",
            "telugu_explanation": "English text missing Telugu script.",
        }
        ref_out = {"outcome_id": "LO-CELL", "description": "Compare plant and animal cells.", "concepts": ["cell"]}
        audit = audit_multimodal_curriculum_consistency(reference_outcome=ref_out, lesson_package=bad_pkg)
        self.assertFalse(audit["consistent"])
        issue_types = {i["issue"] for i in audit["issues"]}
        self.assertIn("contradictory_explanation", issue_types)
        self.assertIn("telugu_quality_or_terminology_error", issue_types)

    def test_version_diff_improvements_and_multilingual_benchmark(self) -> None:
        old_p = parse_curriculum_document(
            {
                "subject": "Science",
                "chapters": [
                    {
                        "chapter": "Electricity",
                        "learning_outcomes": [
                            {"outcome_id": "LO-1", "description": "Understand electric charge.", "concepts": ["Electric Charge"]},
                            {"outcome_id": "LO-2", "description": "Old static electricity note.", "concepts": ["Electric Charge"]},
                        ],
                    }
                ],
            },
            version="v1",
        )
        new_p = parse_curriculum_document(
            {
                "subject": "Science",
                "chapters": [
                    {
                        "chapter": "Electricity",
                        "learning_outcomes": [
                            {"outcome_id": "LO-1", "description": "Understand electric charge and current flow.", "concepts": ["Electric Charge", "Electric Current"]},
                            {"outcome_id": "LO-3", "description": "Apply Ohm's law in simple circuits.", "concepts": ["Voltage", "Resistance"]},
                        ],
                    }
                ],
            },
            version="v2",
            is_official=False,
        )
        mapped = map_outcomes_to_resources(
            learning_outcomes=old_p["learning_outcomes"],
            lessons=[{"id": "PHY_ELEC", "title": "Electric Charge", "concepts": ["Electric Charge"]}],
        )
        diff = analyze_curriculum_version_diff(
            old_curriculum=old_p,
            new_curriculum=new_p,
            existing_mappings=mapped["mappings"],
        )
        self.assertEqual(len(diff["added_outcomes"]), 1)
        self.assertEqual(len(diff["removed_outcomes"]), 1)
        self.assertEqual(len(diff["modified_outcomes"]), 1)
        self.assertIn("PHY_ELEC", diff["impact_report"]["affected_lessons"])
        self.assertTrue(diff["old_content_preserved"])
        self.assertFalse(diff["auto_deleted"])

        ml_bench = run_multilingual_curriculum_benchmark()
        self.assertEqual(ml_bench["benchmark_accuracy"], 1.0)

        ml_bad = verify_bilingual_outcome_alignment(
            outcome_id="LO-3",
            english_text="Explain photosynthesis.",
            telugu_text="మొక్కలలో శ్వాసక్రియ.",
            key_english_terms=["photosynthesis"],
        )
        self.assertFalse(ml_bad["aligned"])

        cov = analyze_curriculum_coverage_gaps(
            learning_outcomes=new_p["learning_outcomes"],
            outcome_mappings=[],
        )
        imps = generate_content_improvements(coverage_report=cov, multilingual_checks=[ml_bad])
        self.assertTrue(imps["all_require_human_review"])
        self.assertGreaterEqual(imps["recommendation_count"], 1)

    def test_unified_engine_offline_and_version_aware_caching(self) -> None:
        engine = CurriculumIntelligenceEngine()
        syl_v1 = {
            "subject": "Science",
            "chapters": [{"chapter": "Electricity", "learning_outcomes": [{"outcome_id": "LO-1", "description": "Explain electric current.", "concepts": ["Electric Current"]}]}],
        }
        syl_v2 = {
            "subject": "Science",
            "chapters": [{"chapter": "Electricity", "learning_outcomes": [{"outcome_id": "LO-1", "description": "Explain electric current and voltage.", "concepts": ["Electric Current", "Voltage"]}]}],
        }
        r1 = engine.analyze(curriculum_source=syl_v1, version="v1", offline_mode=True)
        self.assertTrue(r1["ok"])
        self.assertFalse(r1["gemini_called"])
        self.assertFalse(r1["cache_hit"])

        r1_cached = engine.analyze(curriculum_source=syl_v1, version="v1", offline_mode=True)
        self.assertTrue(r1_cached["cache_hit"])

        # Version change must NOT return stale cached result
        r2 = engine.analyze(curriculum_source=syl_v2, version="v2", offline_mode=True)
        self.assertFalse(r2["cache_hit"])

    def test_unsupported_format_controlled_draft_and_benchmark(self) -> None:
        bad_fmt = parse_curriculum_document("text", format_type="exe_binary")
        self.assertFalse(bad_fmt["ok"])
        self.assertIn("Unsupported", bad_fmt["error"])

        parsed_yr = parse_curriculum_document(
            "Class 8 Science 2026-2027\nChapter 1: Electricity\n1. Understand electric current.",
            format_type="pdf_text",
        )
        self.assertTrue(parsed_yr["ok"])
        self.assertEqual(parsed_yr["academic_year"], "2026-2027")

        draft = generate_controlled_curriculum_draft(
            outcome={
                "outcome_id": "LO-E1",
                "description": "Explain electric current in a circuit.",
                "concepts": ["Electric Current"],
                "source_ref": "sci_v1",
            },
            draft_type="telugu_explanation",
        )
        self.assertTrue(draft["ok"])
        self.assertTrue(draft["requires_human_review"])
        self.assertFalse(draft["officially_approved"])
        self.assertIn("Electric Charge", draft["prerequisites_respected"])

        bench = run_curriculum_benchmark()
        self.assertTrue(bench["extraction_ok"])
        self.assertEqual(bench["mapping_precision"], 1.0)
        self.assertEqual(bench["mapping_recall"], 1.0)
        self.assertTrue(bench["large_doc_200_outcomes_ok"])
        self.assertEqual(bench["gemini_calls"], 0)


if __name__ == "__main__":
    unittest.main()
