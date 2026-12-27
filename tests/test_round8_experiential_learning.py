"""Comprehensive tests for Round 8 Experiential Learning, Oral Viva, Teach-Back & Consistency."""

from __future__ import annotations

import unittest
from unittest.mock import patch

from ai import (
    AdaptiveMultimodalStudio,
    OralVivaSession,
    audit_multimodal_package_consistency,
    conduct_oral_viva_turn,
    evaluate_teach_back,
    evaluate_what_if_prediction,
    generate_what_if_challenge,
    process_speech_input,
    run_guided_experiment,
    run_simulation,
    validate_diagram_spec,
    validate_simulation_params,
)


class _MockTranscriber:
    def transcribe(self, audio_payload, *, language: str = "en") -> str | None:
        return "Electric current is the flow of electric charge in a closed circuit."


class TestRound8ExperientialLearning(unittest.TestCase):
    def test_virtual_lab_deterministic_calculations_and_validation(self) -> None:
        sim = run_simulation("ohms_law", {"voltage_v": 6.0, "resistance_ohm": 20.0})
        self.assertTrue(sim["ok"])
        self.assertEqual(sim["outputs"]["current_a"], 0.3)
        self.assertFalse(sim["gemini_called"])

        series = run_simulation("series_parallel_circuits", {"voltage_v": 6.0, "r1_ohm": 10.0, "r2_ohm": 20.0, "mode": "series"})
        self.assertEqual(series["outputs"]["equivalent_resistance_ohm"], 30.0)

        bad = validate_simulation_params("ohms_law", {"voltage_v": 230.0, "resistance_ohm": 10.0})
        self.assertFalse(bad["ok"])

    def test_what_if_challenge_and_prediction_evaluation(self) -> None:
        sc = generate_what_if_challenge(experiment_id="ohms_law", difficulty="easy")
        self.assertTrue(sc["found"])

        ev = evaluate_what_if_prediction(sc, "The electric current decreases by half.")
        self.assertTrue(ev["prediction_correct"])
        self.assertEqual(ev["actual_direction"], "decreases")
        self.assertEqual(ev["simulated_output"]["current_a"], 0.3)
        self.assertEqual(ev["delta_value"], -0.3)

    def test_oral_viva_and_speech_boundaries(self) -> None:
        off_speech = process_speech_input(audio_payload=b"raw_audio", offline_mode=True)
        self.assertFalse(off_speech["transcribed"])
        self.assertEqual(off_speech["status"], "speech_provider_unavailable")
        self.assertFalse(off_speech["raw_audio_retained"])

        viva = conduct_oral_viva_turn(
            viva_question="What is electric current?",
            expected_concepts=["flow of electric charge", "closed circuit", "ampere"],
            audio_payload=b"raw_audio",
            offline_mode=False,
            transcriber=_MockTranscriber(),
        )
        self.assertTrue(viva["ok"])
        self.assertIn("ampere", viva["missing_concepts"])
        self.assertIn("ampere", viva["follow_up_question"])

    def test_teach_back_and_multimodal_consistency_auditor(self) -> None:
        tb = evaluate_teach_back(
            topic="Electric Current",
            expected_concepts=["flow of electric charge", "closed circuit", "voltage"],
            student_explanation="Electric current is the flow of electric charge in a closed circuit.",
        )
        self.assertEqual(tb["understanding_level"], "partial")
        self.assertIn("voltage", tb["missing_concepts"])

        bad_diag = validate_diagram_spec({"ok": True, "nodes": [{"id": "A"}], "edges": [{"source": "A", "target": "GHOST"}]})
        self.assertFalse(bad_diag["valid"])

    def test_end_to_end_electricity_demo_offline(self) -> None:
        lesson_text = (
            "Electric current is the flow of electric charge through a closed circuit. "
            "Battery voltage pushes electric current, and resistance opposes it."
        )
        with patch("ai.gemini_service.GeminiService.generate", side_effect=AssertionError("Gemini must not be called")):
            studio = AdaptiveMultimodalStudio()
            pkg = studio.build_learning_package(
                lesson_id="PHY_ELEC",
                title="Electricity",
                content=lesson_text,
                root_concept="Electric Current",
                language="bilingual",
                offline_mode=True,
            )
            audit = audit_multimodal_package_consistency(pkg, original_lesson_content=lesson_text)
        self.assertTrue(audit["consistent"])

    def test_guided_experiment_and_multi_turn_oral_viva_session(self) -> None:
        lab = run_guided_experiment(
            "ohms_law",
            student_conclusion="As resistance increases from 5 to 20 ohm, electric current decreases from 1.2 A to 0.3 A.",
        )
        self.assertTrue(lab["ok"])
        self.assertEqual(lab["trial_count"], 3)
        self.assertTrue(lab["passed"])
        self.assertEqual(lab["trials"][0]["outputs"]["current_a"], 1.2)
        self.assertEqual(lab["trials"][2]["outputs"]["current_a"], 0.3)

        viva = OralVivaSession(topic="Photosynthesis", language="en")
        q1 = viva.next_question()
        self.assertEqual(q1["question_index"], 1)
        viva.submit_turn(transcript_text="Plants use sunlight, carbon dioxide, and water.")
        viva.submit_turn(transcript_text="Plants release oxygen gas.")
        summary = viva.build_summary()
        self.assertEqual(summary["completed_turns"], 2)
        self.assertEqual(summary["percentage"], 100.0)
        self.assertIsNone(viva.next_question())


if __name__ == "__main__":
    unittest.main()
