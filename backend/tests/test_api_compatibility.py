import copy
import unittest

from services.api_compatibility import compare_openapi_contracts
from services.api_contract_service import load_openapi_spec


class TestAPICompatibility(unittest.TestCase):
    def setUp(self):
        self.baseline = load_openapi_spec()

    def test_cosmetic_and_additive_changes_are_non_breaking(self):
        candidate = copy.deepcopy(self.baseline)
        candidate["info"]["description"] = "Cosmetic wording update only"
        candidate["paths"]["/api/lessons"]["get"]["summary"] = "Updated summary"
        candidate["paths"]["/api/v2/sample"] = {
            "get": {"responses": {"200": {"description": "Additive endpoint"}}}
        }
        report = compare_openapi_contracts(self.baseline, candidate)
        self.assertTrue(report["compatible"])
        self.assertEqual(report["recommended_bump"], "minor")
        self.assertEqual(report["summary"]["breaking_count"], 0)
        self.assertEqual(report["summary"]["non_breaking_count"], 1)

    def test_detects_breaking_endpoint_field_security_and_status_changes(self):
        candidate = copy.deepcopy(self.baseline)
        del candidate["paths"]["/api/recommendations"]
        del candidate["paths"]["/api/lessons"]["get"]["responses"]["400"]
        candidate["paths"]["/api/lessons"]["get"]["security"] = [{"BearerAuth": []}]
        candidate["components"]["schemas"]["LoginRequest"]["required"].append("device_id")

        report = compare_openapi_contracts(self.baseline, candidate)
        self.assertFalse(report["compatible"])
        self.assertEqual(report["recommended_bump"], "major")
        types = {c["type"] for c in report["breaking_changes"]}
        self.assertIn("removed_endpoint", types)
        self.assertIn("removed_response_status", types)
        self.assertIn("security_changed", types)
        self.assertIn("added_required_request_field", types)


if __name__ == "__main__":
    unittest.main()
