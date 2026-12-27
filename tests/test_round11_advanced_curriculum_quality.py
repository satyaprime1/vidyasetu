"""Round 11 Advanced AI Curriculum Quality, Consistency, Accessibility & Transfer Tests."""

from __future__ import annotations

from unittest.mock import patch

from ai.curriculum_intelligence import (
    CurriculumIntelligenceEngine,
    analyze_cognitive_load,
    analyze_concept_drift,
    analyze_outcome_transfer_coverage,
    analyze_resource_equity,
    audit_curriculum_accessibility,
    audit_pedagogical_quality,
    detect_concept_consistency,
    map_outcomes_to_resources,
    run_advanced_curriculum_benchmark,
)


class TestPedagogicalQualityAndCognitiveLoad:
    def test_complex_explanation_excessive_terminology_and_missing_scaffolding(self) -> None:
        lessons = [
            {
                "id": "L_COMPLEX",
                "title": "Potential Difference and Drift",
                "concepts": ["Voltage", "Resistance"],
                "source_ref": "Ch12:p142",
                "content": (
                    "Electromotive force induces electron drift across ohmic impedance and resistivity "
                    "while capacitance and reactance modulate potential difference in the circuit."
                ),
            }
        ]
        res = audit_pedagogical_quality(lessons=lessons, grade="Class 8", known_prerequisites=[])
        assert res["ok"] is True
        assert res["assesses_material_only"] is True
        assert res["measures_student_ability"] is False

        report = res["pedagogical_quality_report"]["lesson_reports"][0]
        issue_types = {i["issue_type"] for i in report["identified_difficulties"]}
        assert "missing_prerequisite_explanation" in issue_types
        assert "excessive_technical_terminology" in issue_types
        assert "missing_scaffolding" in issue_types
        assert "Electric Current" in res["missing_prerequisite_concepts"]

    def test_inappropriate_example_difficulty_and_dense_section(self) -> None:
        cog = analyze_cognitive_load(
            "Voltage Resistance Current Charge Circuit Ohm Ampere Volt.",
            concepts=["Voltage", "Resistance", "Electric Current", "Electric Charge"],
            grade="Class 8",
            source_ref="Ch12:p143",
        )
        assert cog["ok"] is True
        assert "excessive_concept_density" in cog["cognitive_load_flags"]

        lessons = [
            {
                "id": "L_EX",
                "title": "Simple Circuit",
                "concepts": ["Electric Current"],
                "source_ref": "Ch12:p140",
                "content": "Step 1: Electric current is the flow of electric charge. For example, a torch battery lights a bulb.",
                "examples": [
                    "Consider a non-ohmic semiconductor rectifier with thermionic emission under high-frequency impedance."
                ],
            }
        ]
        res = audit_pedagogical_quality(lessons=lessons, grade="Class 8", known_prerequisites=["Electric Charge"])
        issue_types = {i["issue_type"] for i in res["identified_cognitive_difficulties"]}
        assert "inappropriate_example_difficulty" in issue_types


class TestConceptConsistencyAndDrift:
    def test_authoritative_source_beats_majority_and_detects_formula_unit_contradictions(self) -> None:
        # 1 authoritative source vs 2 wrong non-authoritative sources (never majority vote!)
        resources = [
            {
                "resource_id": "TB_OFFICIAL",
                "resource_type": "textbook_chapter",
                "concept_id": "Ohm's Law",
                "content": "V = I * R. Electric current is measured in ampere. Resistance opposes current.",
                "source_ref": "SCERT_Ch12:p142",
                "is_authoritative": True,
                "outcome_description": "Apply Ohm's Law in simple DC circuits.",
            },
            {
                "resource_id": "NOTES_BAD_1",
                "resource_type": "learning_notes",
                "concept_id": "Ohm's Law",
                "content": "V = I / R. Electric current is measured in volts.",
                "source_ref": "Notes_A:p2",
                "is_authoritative": False,
                "outcome_description": "Memorise Ohm's Law formula only.",
            },
            {
                "resource_id": "AUDIO_BAD_2",
                "resource_type": "audio_script",
                "concept_id": "Ohm's Law",
                "content": "V = I / R. Resistance increases current in a closed circuit.",
                "source_ref": "Audio_A:s1",
                "is_authoritative": False,
            },
        ]
        res = detect_concept_consistency(resources=resources)
        assert res["majority_vote_used"] is False
        assert res["auto_overwritten"] is False
        assert res["consistent"] is False

        types = {i["inconsistency_type"] for i in res["issues"]}
        assert "incorrect_formula" in types
        assert "inconsistent_units" in types
        assert "contradictory_definitions" in types
        assert "inconsistent_learning_outcome_description" in types
        for issue in res["issues"]:
            assert issue["human_review_required"] is True
            assert issue["auto_overwritten"] is False
            assert len(issue["source_references"]) >= 1

    def test_unresolved_without_authoritative_source_and_concept_drift(self) -> None:
        drift = analyze_concept_drift(
            previous_resources=[
                {
                    "resource_id": "OLD_SYL",
                    "concept_id": "Pressure",
                    "content": "Pressure = Force * Area.",
                    "source_ref": "Syl_2024:p5",
                }
            ],
            current_resources=[
                {
                    "resource_id": "NEW_SYL",
                    "concept_id": "Pressure",
                    "content": "Pressure = Force / Area.",
                    "source_ref": "Syl_2026:p5",
                    "is_authoritative": True,
                }
            ],
        )
        assert drift["drift_issue_count"] >= 1
        assert drift["auto_overwritten"] is False


class TestAccessibilityAndResourceEquity:
    def test_language_and_material_accessibility_checks(self) -> None:
        lessons = [
            {
                "id": "L_ACC",
                "title": "Circuits",
                "concepts": ["Electric Current"],
                "source_ref": "Ch12:p141",
                "content": (
                    "Electromotive force drives electron drift through resistive impedance across "
                    "multiple nodes in a circuit without any step-by-step structure or glossary "
                    "and this sentence continues with excessive clauses that make reading difficult "
                    "for learners who need clear structured explanations and short sentences "
                    "when studying electric current, potential difference, and resistance in "
                    "everyday household circuits and school science laboratory experiments."
                ),
                "has_diagram": True,
                # Missing diagram_description and telugu_explanation
            }
        ]
        res = audit_curriculum_accessibility(lessons=lessons, grade="Class 8")
        assert res["diagnoses_disabilities"] is False
        assert res["accessible"] is False
        types = {i["issue_type"] for i in res["issues"]}
        assert "missing_telugu_explanation" in types
        assert "missing_diagram_description" in types
        assert "missing_structured_explanation" in types

    def test_resource_equity_unavailable_equipment_and_offline_requirement(self) -> None:
        res = analyze_resource_equity(
            activities=[
                {
                    "experiment_id": "ACT_LAB",
                    "title": "Oscilloscope Current Measurement",
                    "concepts": ["Electric Current"],
                    "required_components": ["digital oscilloscope", "bench power supply"],
                    "description": "Visit https://example.com/circuit-sim to run this online only lab.",
                    "source_ref": "Lab:p4",
                }
            ],
            unavailable_resources=["digital oscilloscope", "bench power supply"],
            offline_only=True,
        )
        assert res["assumes_socioeconomic_background"] is False
        types = {i["issue_type"] for i in res["issues"]}
        assert "unavailable_equipment" in types
        assert "requires_continuous_internet" in types
        assert any(r.get("simulation_alternatives") for r in res["recommendations"])


class TestOutcomeTransferCoverage:
    def test_recall_only_vs_application_and_duplicate_invalid_filtering(self) -> None:
        outcomes = [
            {
                "outcome_id": "LO-OHM",
                "description": "Understand and apply voltage, current and resistance.",
                "concepts": ["Ohm's Law", "Voltage", "Electric Current", "Resistance"],
                "expected_cognitive_level": "Applying",
                "source_ref": "Syl:LO-OHM",
            }
        ]
        questions = [
            {"id": "Q1", "question": "Define Ohm's law.", "concepts": ["Ohm's Law"], "difficulty": "easy"},
            {"id": "Q1_DUP", "question": "Define Ohm's law.", "concepts": ["Ohm's Law"], "difficulty": "easy"},
        ]
        mapped = map_outcomes_to_resources(learning_outcomes=outcomes, questions=questions)
        # Inject an uncertain/invalid mapping to verify it is excluded from transfer credit
        mapped["mappings"][0]["activities"] = [
            {"resource_id": "ACT_WEAK", "title": "Unrelated task", "match_score": 0.2, "uncertain_review_required": True}
        ]

        res = analyze_outcome_transfer_coverage(
            learning_outcomes=outcomes,
            outcome_mappings=mapped["mappings"],
            questions=questions,
        )
        rep = res["outcome_transfer_reports"][0]
        assert rep["recall_only_detected"] is True
        assert rep["has_transfer_opportunity"] is False
        assert "Q1_DUP" in rep["duplicate_resources_excluded"]
        assert "ACT_WEAK" in rep["invalid_mappings_excluded"]
        rec_types = {r["activity_type"] for r in rep["recommended_activities"]}
        assert "numerical_problem" in rec_types
        assert "virtual_experiment" in rec_types

    def test_application_and_experiment_satisfy_transfer(self) -> None:
        outcomes = [
            {
                "outcome_id": "LO-OHM",
                "description": "Apply Ohm's law in circuits.",
                "concepts": ["Ohm's Law", "Electric Current"],
                "expected_cognitive_level": "Applying",
            }
        ]
        questions = [
            {"id": "Q_NUM", "question": "Calculate current when V=6V and R=3 ohm.", "concepts": ["Ohm's Law"], "difficulty": "medium"}
        ]
        activities = [
            {"experiment_id": "ohms_law", "title": "Ohm's Law Virtual Lab", "concepts": ["Ohm's Law", "Electric Current"]}
        ]
        mapped = map_outcomes_to_resources(learning_outcomes=outcomes, questions=questions, activities=activities)
        res = analyze_outcome_transfer_coverage(
            learning_outcomes=outcomes,
            outcome_mappings=mapped["mappings"],
            questions=questions,
            activities=activities,
        )
        rep = res["outcome_transfer_reports"][0]
        assert rep["recall_only_detected"] is False
        assert rep["has_transfer_opportunity"] is True


class TestUnifiedEngineOfflineAndBenchmark:
    def test_unified_engine_with_mocked_online_provider_never_calls_gemini(self) -> None:
        engine = CurriculumIntelligenceEngine()
        syllabus = {
            "subject": "Science",
            "grade": "Class 8",
            "chapters": [
                {
                    "chapter": "Electricity",
                    "learning_outcomes": [
                        {
                            "outcome_id": "LO-1",
                            "description": "Understand relationship between voltage, current and resistance.",
                            "concepts": ["Ohm's Law", "Voltage", "Electric Current", "Resistance"],
                            "expected_cognitive_level": "Applying",
                            "practical_required": True,
                        }
                    ],
                }
            ],
        }
        lessons = [
            {
                "id": "L1",
                "title": "Ohm's Law",
                "concepts": ["Ohm's Law", "Voltage", "Resistance"],
                "content": "Potential difference drives electron drift against impedance and resistivity.",
                "source_ref": "Ch12:p142",
                "has_diagram": True,
            }
        ]
        questions = [{"id": "Q1", "question": "Define Ohm's law.", "concepts": ["Ohm's Law"], "difficulty": "easy"}]
        activities = [
            {
                "experiment_id": "ACT1",
                "title": "Circuit Lab",
                "concepts": ["Electric Current"],
                "required_components": ["digital multimeter"],
                "source_ref": "Lab:p1",
            }
        ]

        with patch("ai.gemini_service.GeminiService._get_client", side_effect=AssertionError("Online AI must not be called offline")):
            out = engine.analyze(
                curriculum_source=syllabus,
                lessons=lessons,
                questions=questions,
                activities=activities,
                unavailable_resources=["digital multimeter"],
                offline_mode=True,
            )

        assert out["ok"] is True
        assert out["gemini_called"] is False
        assert out["pedagogical_quality_audit"] is not None
        assert out["accessibility_audit"] is not None
        assert out["resource_equity"] is not None
        assert out["outcome_transfer_coverage"] is not None
        assert out["pedagogical_recommendations"]["all_require_human_review"] is True

    def test_advanced_benchmark_runs_cleanly(self) -> None:
        bench = run_advanced_curriculum_benchmark()
        assert bench["distinguishes_auto_vs_verified"] is True
        assert bench["pedagogical_quality"]["recall"] >= 0.75
        assert bench["concept_consistency"]["matched_count"] == 2
        assert bench["outcome_transfer"]["recall_only_detected"] is True
        assert bench["offline_gemini_calls"] == 0

    def test_conflicting_examples_section_jumps_and_large_doc_chunking(self) -> None:
        from ai.curriculum_intelligence import parse_curriculum_document

        # 1. Conflicting worked examples across two resources
        cons = detect_concept_consistency(
            resources=[
                {
                    "resource_id": "EX_AUTH",
                    "concept_id": "Ohm's Law",
                    "content": "Example: Given V = 6 V and R = 3 ohm, I = 2 A.",
                    "examples": ["When V = 6 V and R = 3 ohm, current I = 2 A."],
                    "source_ref": "Ch12:ex1",
                    "is_authoritative": True,
                },
                {
                    "resource_id": "EX_WRONG",
                    "concept_id": "Ohm's Law",
                    "content": "Example: Given V = 6 V and R = 3 ohm, I = 18 A.",
                    "examples": ["When V = 6 V and R = 3 ohm, current I = 18 A."],
                    "source_ref": "Notes:ex1",
                    "is_authoritative": False,
                },
            ]
        )
        assert any(i["inconsistency_type"] == "conflicting_examples" for i in cons["issues"])

        # 2. Section-level abrupt stage jump inside one lesson
        ped = audit_pedagogical_quality(
            lessons=[
                {
                    "id": "L_SEC",
                    "title": "Electricity and Motion",
                    "concepts": ["Electric Current"],
                    "source_ref": "Ch12:p140",
                    "content": "Step 1: Electric current is flow of charge. For example, a torch bulb glows.",
                    "sections": [
                        {"section_id": "s1", "concepts": ["Electric Current"], "content": "Current flows in a closed wire."},
                        {"section_id": "s2", "concepts": ["Density"], "content": "Density is mass per unit volume."},
                    ],
                }
            ],
            known_prerequisites=["Electric Charge"],
        )
        assert any(i["issue_type"] == "abrupt_stage_jump" for i in ped["identified_cognitive_difficulties"])

        # 3. Large plain-text document chunking
        large_text = "\n".join(
            ["Class 8 Science 2026-2027", "Chapter 1: Electricity"]
            + [f"{i}. Understand electric circuit concept {i} in detail for practical learning." for i in range(1, 60)]
        )
        parsed = parse_curriculum_document(large_text, source_name="large_elec")
        assert parsed["ok"] is True
        assert parsed["chunk_count"] >= 2
        assert len(parsed["chunks"]) == parsed["chunk_count"]
