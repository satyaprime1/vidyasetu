"""Tests for VidyaSetu Cognitive AI Engine, Knowledge Graph, Gap Prediction, and 13-Step Electricity Demo."""

from __future__ import annotations

import unittest
from pathlib import Path
from types import SimpleNamespace

from ai import (
    CognitiveAIEngine,
    ConceptGraph,
    ConceptNode,
    TEACHING_STRATEGIES,
    VidyaSetuAssistant,
    build_class8_curriculum_graph,
    evaluate_gap_predictor,
    extract_concepts_from_lessons,
    predict_learning_gaps,
    select_teaching_strategy,
)
from ai.config import AIConfig
from ai.tutor import GuidedLearningEngine


class _ElecModels:
    def __init__(self, text: str) -> None:
        self.text = text
        self.calls = 0

    def generate_content(self, *, model: str, contents: str, config: dict):
        self.calls += 1
        return SimpleNamespace(text=self.text)


class _ElecClient:
    def __init__(self, text: str) -> None:
        self.models = _ElecModels(text)


class TestCognitiveAIEngine(unittest.TestCase):
    """Verify ConceptGraph, Gap Predictor, Strategy Selector, Evaluation, and 13-Step Demo."""

    def test_concept_graph_traversal_and_circular_detection(self) -> None:
        g = build_class8_curriculum_graph()
        seq = g.get_learning_sequence("Resistance")
        self.assertEqual(seq, ["Electric Charge", "Electric Current", "Voltage", "Resistance"])

        missing = g.find_missing_prerequisites("Voltage", mastered_concepts={"Electric Charge"})
        self.assertEqual(missing, ["Electric Current"])

        with self.assertRaises(ValueError):
            g.add_relationship("Resistance", "prerequisite_of", "Electric Charge")

        with self.assertRaises(ValueError):
            g.add_relationship("Voltage", "prerequisite_of", "Voltage")

    def test_new_student_insufficient_data_and_prediction_evaluation(self) -> None:
        g = build_class8_curriculum_graph()
        new_student_gaps = predict_learning_gaps(concept_graph=g, topic_profiles=[])
        self.assertTrue(all(p["risk_level"] == "insufficient_data" for p in new_student_gaps))
        self.assertTrue(all(p["confidence"] == "low" for p in new_student_gaps))

        eval_report = evaluate_gap_predictor()
        self.assertEqual(eval_report["dataset_label"], "synthetic_test_data_only")
        self.assertGreater(
            eval_report["graph_predictor_metrics"]["f1_score"],
            eval_report["baseline_metrics"]["f1_score"],
        )

    def test_teaching_strategy_selector_independence(self) -> None:
        s1 = select_teaching_strategy(mastery_status="needs_revision", has_learning_gap=True)
        s2 = select_teaching_strategy(previous_outcome="struggled")
        s3 = select_teaching_strategy(mastery_status="developing")
        s4 = select_teaching_strategy(mastery_status="mastered")
        for s in (s1, s2, s3, s4):
            self.assertIn(s["strategy"], TEACHING_STRATEGIES)
        self.assertEqual(s1["strategy"], "SIMPLE_EXPLANATION")
        self.assertEqual(s2["strategy"], "ANALOGY_BASED_EXPLANATION")
        self.assertEqual(s3["strategy"], "SOCRATIC_QUESTIONING")
        self.assertEqual(s4["strategy"], "TARGETED_PRACTICE")

    def test_13_step_electricity_judge_demonstration_and_offline_mode(self) -> None:
        client = _ElecClient("విద్యుత్ ప్రవాహం (Electric Current) అంటే ఆవేశాల ప్రవాహం.")
        assistant = VidyaSetuAssistant(config=AIConfig(api_key="demo-key"), client=client)
        engine = CognitiveAIEngine(tutor=GuidedLearningEngine(assistant))

        # Synthetic student struggling with prerequisite Electric Charge
        attempts = [
            {"lesson_id": "PHY_ELEC", "topic": "Electric Charge", "score": 1, "total_questions": 5, "incorrect_topics": ["Electric Charge"]},
            {"lesson_id": "PHY_ELEC", "topic": "Electric Charge", "score": 2, "total_questions": 5, "incorrect_topics": ["Electric Charge"]},
        ]
        intervention = engine.deliver_intervention(
            concept="Electric Current",
            question="విద్యుత్ ప్రవాహం అంటే ఏమిటి?",
            language="te",
            progress_records=[{"lesson_id": "PHY_ELEC", "status": "in_progress"}],
            quiz_attempts=attempts,
            lesson_content="విద్యుత్ ప్రవాహం (Electric current) is produced when electric charge flows.",
            is_online=True,
        )
        self.assertEqual(intervention["gap_prediction"]["risk_level"], "medium")
        self.assertIn("Electric Charge", intervention["gap_prediction"]["weak_prerequisites"])
        self.assertEqual(intervention["selected_strategy"]["strategy"], "SIMPLE_EXPLANATION")
        self.assertTrue(intervention["tutor_response"]["success"])
        self.assertEqual(intervention["tutor_response"]["language"], "te")
        self.assertIn(intervention["grounding"]["grounding_status"], {"lesson_supported", "general_knowledge"})
        self.assertEqual(intervention["explainable_recommendations"][0]["recommended_topic"], "Electric Charge")

        outcome = engine.evaluate_outcome(
            topic="Electric Charge",
            strategy_used=intervention["selected_strategy"]["strategy"],
            initial_score=1,
            initial_total=5,
            final_score=5,
            final_total=5,
            corrected_misconceptions=["Electric Charge"],
            quiz_attempts=attempts,
        )
        self.assertEqual(outcome["intervention_outcome"], "positive_change_observed")
        self.assertEqual(outcome["observed_delta_percent"], 80.0)
        self.assertIn("learner_profile", outcome["updated_knowledge_state"])

        # Extract concepts dynamically from Class 8 sample lessons
        import json
        lessons = json.loads(
            (Path(__file__).resolve().parent.parent / "data" / "class8_sample_lessons.json").read_text(encoding="utf-8")
        )["lessons"]
        extracted = extract_concepts_from_lessons(lessons)
        self.assertIn("Cell Structure", extracted.nodes)
        self.assertEqual(extracted.nodes["Cell Structure"].lesson_id, "BIO001")

        # Offline cognitive engine never calls Gemini
        calls_before = client.models.calls
        offline_int = engine.deliver_intervention(
            concept="Friction",
            question="Explain friction",
            language="te",
            quiz_attempts=attempts,
            is_online=False,
        )
        self.assertEqual(client.models.calls, calls_before)
        self.assertTrue(offline_int["tutor_response"]["success"])
        self.assertFalse(offline_int["tutor_response"]["is_generative"])


if __name__ == "__main__":
    unittest.main()
