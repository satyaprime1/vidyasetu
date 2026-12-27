import copy
import json
import os
import tempfile
import unittest

from app import create_app
from config import Config
from services.api_contract_service import (
    clear_openapi_cache,
    load_openapi_spec,
    validate_flask_against_openapi,
    validate_openapi_structure,
)


class TestAPIContracts(unittest.TestCase):
    def setUp(self):
        clear_openapi_cache()
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "contracts.db")

        class TestCfg(Config):
            DATABASE_PATH = self.db_path
            TESTING = True

        self.app = create_app(TestCfg)

    def tearDown(self):
        clear_openapi_cache()
        self.tmpdir.cleanup()

    def test_live_flask_app_matches_openapi_31_spec(self):
        spec = load_openapi_spec()
        self.assertEqual(validate_openapi_structure(spec), [])
        report = validate_flask_against_openapi(self.app, spec=spec)
        self.assertTrue(report["valid"], report)
        self.assertEqual(report["missing_from_spec"], [])
        self.assertEqual(report["missing_from_app"], [])
        self.assertEqual(report["path_parameter_mismatches"], [])

    def test_detects_missing_and_unexpected_endpoints_and_cli(self):
        spec = copy.deepcopy(load_openapi_spec())
        del spec["paths"]["/api/health"]
        spec["paths"]["/api/nonexistent"] = {
            "get": {"responses": {"200": {"description": "Ghost"}}}
        }
        report = validate_flask_against_openapi(self.app, spec=spec)
        self.assertFalse(report["valid"])
        self.assertTrue(
            any(e["path"] == "/api/health" for e in report["missing_from_spec"])
        )
        self.assertTrue(
            any(e["path"] == "/api/nonexistent" for e in report["missing_from_app"])
        )

        runner = self.app.test_cli_runner()
        cli_ok = runner.invoke(args=["api-contract-check"])
        self.assertEqual(cli_ok.exit_code, 0, cli_ok.output)

        bad_spec_path = os.path.join(self.tmpdir.name, "bad_openapi.json")
        with open(bad_spec_path, "w", encoding="utf-8") as fh:
            json.dump(spec, fh)
        cli_fail = runner.invoke(args=["api-contract-check", "--spec", bad_spec_path])
        self.assertNotEqual(cli_fail.exit_code, 0)


if __name__ == "__main__":
    unittest.main()
