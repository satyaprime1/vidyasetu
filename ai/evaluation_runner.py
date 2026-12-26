"""Repeatable evaluation runner executing JSON benchmark datasets against VidyaSetuAssistant."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from ai.assistant import VidyaSetuAssistant
from ai.config import AIConfig
from ai.evaluator import evaluate_ai_response

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


class _StaticMockModels:
    def __init__(self, text: str) -> None:
        self._text = text

    def generate_content(self, *, model: str, contents: str, config: dict):
        return SimpleNamespace(text=self._text)


class _StaticMockClient:
    def __init__(self, text: str) -> None:
        self.models = _StaticMockModels(text)


def _load_json(path: Path) -> Any:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def run_evaluation_suite(data_dir: Path | str | None = None) -> dict[str, Any]:
    """Run tutor, quiz, telugu, and offline JSON datasets and return aggregate metrics."""

    base = Path(data_dir) if data_dir is not None else DATA_DIR
    expected_map = _load_json(base / "expected_responses.json") or {}
    results: list[dict[str, Any]] = []

    for fname in ("tutor_test_cases.json", "telugu_test_cases.json"):
        cases = _load_json(base / fname) or []
        for case in cases:
            cid = case["id"]
            assistant = VidyaSetuAssistant(
                config=AIConfig(api_key="eval-key"),
                client=_StaticMockClient(case["mock_response"]),
            )
            resp = assistant.ask(
                question=case["question"],
                language=case.get("language", "te"),
                subject=case.get("subject"),
                lesson_id=case.get("lesson_id"),
                lesson_content=case.get("lesson_content"),
                is_online=True,
            ).to_dict()
            exp = expected_map.get(cid, {})
            eval_report = evaluate_ai_response(
                question=case["question"],
                response_payload=resp,
                lesson_content=case.get("lesson_content"),
                expected_keywords=exp.get("expected_keywords"),
            )
            results.append({"id": cid, "dataset": fname, "passed": eval_report["overall_pass"], "report": eval_report})

    quiz_cases = _load_json(base / "quiz_test_cases.json") or []
    for case in quiz_cases:
        cid = case["id"]
        assistant = VidyaSetuAssistant(
            config=AIConfig(api_key="eval-key"),
            client=_StaticMockClient(case["mock_response"]),
        )
        resp = assistant.ask(
            question=case["question"],
            language=case.get("language", "en"),
            subject=case.get("subject"),
            response_type="practice_questions",
            is_online=True,
        ).to_dict()
        passed = bool(resp["success"] and isinstance(resp.get("structured_data"), list) and len(resp["structured_data"][0]["options"]) == 4)
        results.append({"id": cid, "dataset": "quiz_test_cases.json", "passed": passed})

    offline_cases = _load_json(base / "offline_test_cases.json") or []
    for case in offline_cases:
        cid = case["id"]
        assistant = VidyaSetuAssistant(config=AIConfig(api_key=None), client=None)
        resp = assistant.ask(
            question=case["question"],
            language=case.get("language", "en"),
            subject=case.get("subject"),
            is_online=False,
        ).to_dict()
        passed = resp["source"] == case["expected_source"] and not resp["is_generative"]
        results.append({"id": cid, "dataset": "offline_test_cases.json", "passed": passed})

    total = len(results)
    passed_count = sum(1 for r in results if r["passed"])
    return {
        "total": total,
        "passed": passed_count,
        "failed": total - passed_count,
        "pass_rate_percent": round((passed_count / total) * 100, 1) if total > 0 else 0.0,
        "results": results,
    }
