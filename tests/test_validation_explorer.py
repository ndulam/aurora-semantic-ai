
import unittest

from rdflib import RDF

from services.enterprise_knowledge_service import (
    EnterpriseKnowledgeService,
)

from services.validation_explorer_service import (
    ValidationExplorerService,
    AW,
)


class TestValidationExplorer(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.knowledge = EnterpriseKnowledgeService()

        cls.explorer = ValidationExplorerService(
            cls.knowledge
        )

    def test_overview(self):

        result = self.explorer.get_overview()

        self.assertEqual(
            result["status"], "ACCEPTED"
        )

        self.assertEqual(
            result["asserted_triples"], 114
        )

        self.assertEqual(
            result["reasoned_triples"], 419
        )

        self.assertTrue(
            result["input_validation"]["conforms"]
        )

        self.assertTrue(
            result["inferred_validation"]["conforms"]
        )

    def test_input_constraint_count(self):

        constraints = self.explorer.get_constraints(
            "input"
        )

        self.assertEqual(len(constraints), 10)

    def test_inferred_constraint_count(self):

        constraints = self.explorer.get_constraints(
            "inferred"
        )

        self.assertEqual(len(constraints), 1)

        self.assertEqual(
            constraints[0]["property"],
            "portfolioHasExposureTo",
        )

    def test_inverse_path_constraint(self):

        constraints = self.explorer.get_constraints(
            "input"
        )

        self.assertTrue(
            any(
                row["property"] == "inverse(ownsPortfolio)"
                for row in constraints
            )
        )

    def test_market_value_constraint(self):

        constraints = self.explorer.get_constraints(
            "input"
        )

        row = next(
            row for row in constraints
            if row["property"] == "marketValue"
        )

        self.assertIn(
            "Minimum value: 0",
            row["constraints"],
        )

        self.assertIn(
            "integer",
            row["constraints"],
        )

        self.assertIn(
            "decimal",
            row["constraints"],
        )

    def test_valid_experiment(self):

        result = self.explorer.run_experiment(
            "valid"
        )

        self.assertEqual(
            result["status"], "ACCEPTED"
        )

        self.assertTrue(
            result["reasoning_executed"]
        )

        self.assertTrue(
            result["inferred_validation"]["conforms"]
        )

    def test_missing_identifier(self):

        result = self.explorer.run_experiment(
            "missing_id"
        )

        self.assertEqual(
            result["status"], "REJECTED"
        )

        self.assertEqual(
            result["input_validation"]["violation_count"],
            1,
        )

    def test_invalid_market_value(self):

        result = self.explorer.run_experiment(
            "invalid_value"
        )

        self.assertEqual(
            result["status"], "REJECTED"
        )

        self.assertEqual(
            result["input_validation"]["violation_count"],
            2,
        )

    def test_negative_market_value(self):

        result = self.explorer.run_experiment(
            "negative_value"
        )

        self.assertEqual(
            result["input_validation"]["violation_count"],
            1,
        )

    def test_missing_owner(self):

        result = self.explorer.run_experiment(
            "missing_owner"
        )

        self.assertEqual(
            result["input_validation"]["violation_count"],
            2,
        )

    def test_missing_holdings(self):

        result = self.explorer.run_experiment(
            "missing_holdings"
        )

        self.assertEqual(
            result["input_validation"]["violation_count"],
            1,
        )

    def test_unknown_product(self):

        result = self.explorer.run_experiment(
            "unknown_product"
        )

        self.assertEqual(
            result["status"], "REJECTED"
        )

        self.assertEqual(
            result["input_validation"]["violation_count"],
            1,
        )

    def test_multiple_identifiers(self):

        result = self.explorer.run_experiment(
            "duplicate_id"
        )

        self.assertEqual(
            result["input_validation"]["violation_count"],
            1,
        )

    def test_invalid_portfolio(self):

        result = self.explorer.run_experiment(
            "invalid_portfolio"
        )

        self.assertEqual(
            result["candidate_triples"], 116
        )

        self.assertEqual(
            result["input_validation"]["violation_count"],
            5,
        )

    def test_rejected_candidate_skips_reasoning(self):

        result = self.explorer.run_experiment(
            "invalid_portfolio"
        )

        self.assertFalse(
            result["reasoning_executed"]
        )

        self.assertIsNone(
            result["inferred_validation"]
        )

        self.assertEqual(
            result["stage"],
            "INPUT_VALIDATION",
        )

    def test_experiment_isolation(self):

        asserted_before = set(
            self.knowledge.asserted
        )

        reasoned_before = set(
            self.knowledge.reasoned
        )

        for scenario in self.explorer.get_scenarios():

            self.explorer.run_experiment(scenario)

        self.assertEqual(
            set(self.knowledge.asserted),
            asserted_before,
        )

        self.assertEqual(
            set(self.knowledge.reasoned),
            reasoned_before,
        )

        self.assertNotIn(
            (AW.PF999, RDF.type, AW.Portfolio),
            self.knowledge.asserted,
        )

    def test_exposure_validation_comparison(self):

        result = (
            self.explorer.compare_exposure_validation()
        )

        self.assertFalse(
            result["before_reasoning"]["conforms"]
        )

        self.assertEqual(
            result["before_reasoning"]["violation_count"],
            2,
        )

        self.assertTrue(
            result["after_reasoning"]["conforms"]
        )

        self.assertEqual(
            result["after_reasoning"]["violation_count"],
            0,
        )

    def test_unknown_product_reasoning(self):

        result = (
            self.explorer.compare_unknown_product()
        )

        self.assertFalse(
            result["type_before_reasoning"]
        )

        self.assertTrue(
            result["type_after_reasoning"]
        )

        self.assertFalse(
            result["before_reasoning"]["conforms"]
        )

        self.assertFalse(
            result["after_reasoning"]["conforms"]
        )

    def test_baseline_reports(self):

        reports = self.explorer.get_baseline_reports()

        for stage in ["input", "inferred"]:

            self.assertTrue(
                reports[stage]["conforms"]
            )

            self.assertEqual(
                reports[stage]["violation_count"],
                0,
            )

            self.assertIn(
                "ValidationReport",
                reports[stage]["report_turtle"],
            )

    def test_unknown_scenario(self):

        with self.assertRaises(ValueError):

            self.explorer.run_experiment(
                "unsupported_scenario"
            )


if __name__ == "__main__":

    unittest.main()
