"""Bilingual test dataset covering Telugu, English, mixed input, and formulas."""

from __future__ import annotations

import unittest
from types import SimpleNamespace

from ai.assistant import VidyaSetuAssistant
from ai.config import AIConfig
from ai.evaluator import evaluate_ai_response

BILINGUAL_DATASET = (
    {
        "id": "BI-SCI-TE",
        "subject": "Science",
        "question": "కిరణజన్య సంయోగక్రియలో CO2 మరియు H2O పాత్ర ఏమిటి?",
        "language": "te",
        "mock_response": "కిరణజన్య సంయోగక్రియలో మొక్కలు CO2 మరియు H2O సహాయంతో ఆహారం తయారు చేస్తాయి.",
    },
    {
        "id": "BI-PHY-EN",
        "subject": "Science",
        "question": "Explain pressure formula P = F / A for Class 8",
        "language": "en",
        "mock_response": "Pressure is force per unit area, written as P = F / A.",
    },
    {
        "id": "BI-MIX-01",
        "subject": "Mathematics",
        "question": "linear equation 2x + 4 = 10 ఎలా solve చేయాలి?",
        "language": "bilingual",
        "mock_response": "2x + 4 = 10 సమీకరణంలో 2x = 6, కాబట్టి x = 3. In English: subtract 4 and divide by 2.",
    },
)


class _DatasetModels:
    def __init__(self, text: str) -> None:
        self.text = text

    def generate_content(self, *, model: str, contents: str, config: dict):
        return SimpleNamespace(text=self.text)


class _DatasetClient:
    def __init__(self, text: str) -> None:
        self.models = _DatasetModels(text)


class TestBilingualDataset(unittest.TestCase):
    """Verify Telugu, English, mixed-language, formula, and Unicode preservation."""

    def test_bilingual_dataset_cases_pass_evaluator(self) -> None:
        for case in BILINGUAL_DATASET:
            with self.subTest(case=case["id"]):
                assistant = VidyaSetuAssistant(
                    config=AIConfig(api_key="valid-key"),
                    client=_DatasetClient(case["mock_response"]),
                )
                res = assistant.ask(
                    question=case["question"],
                    language=case["language"],
                    subject=case["subject"],
                    is_online=True,
                ).to_dict()

                self.assertTrue(res["success"])
                self.assertEqual(res["language"], case["language"])
                report = evaluate_ai_response(question=case["question"], response_payload=res)
                self.assertTrue(report["overall_pass"], msg=f"Failed evaluation: {report}")


if __name__ == "__main__":
    unittest.main()
