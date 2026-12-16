
import unittest

from services.enterprise_knowledge_service import (
    EnterpriseKnowledgeService
)

from services.reasoning_explorer_service import (
    ReasoningExplorerService
)


class TestReasoningExplorer(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.knowledge = EnterpriseKnowledgeService()

        cls.explorer = ReasoningExplorerService(
            cls.knowledge
        )

    def test_reasoning_statistics(self):

        result = self.explorer.get_statistics()

        self.assertEqual(
            result["asserted_triples"], 114
        )

        self.assertEqual(
            result["reasoned_triples"], 419
        )

        self.assertEqual(
            result["inferred_triples"], 305
        )

        self.assertEqual(
            result["business_exposure_inferences"], 8
        )

        self.assertEqual(
            result["other_inferences"], 297
        )

    def test_predicate_distribution(self):

        distribution = (
            self.explorer.get_predicate_distribution()
        )

        self.assertEqual(
            sum(
                item["count"]
                for item in distribution
            ),
            305
        )

    def test_business_exposure_inferences(self):

        rows = (
            self.explorer
            .get_business_exposure_inferences()
        )

        self.assertEqual(len(rows), 8)

        self.assertTrue(
            all(
                row["knowledge_type"] == "inferred"
                for row in rows
            )
        )

    def test_asset_class_discovery(self):

        self.assertEqual(
            set(self.explorer.get_asset_classes()),
            {"Cash", "Equity", "FixedIncome"}
        )

    def test_fixed_income_derivation(self):

        result = self.explorer.get_exposure_derivation(
            "C001",
            "FixedIncome"
        )

        self.assertTrue(
            result["explanation"]["established"]
        )

        self.assertEqual(
            result["derivation_count"],
            1
        )

        derivation = result["derivations"][0]

        self.assertEqual(
            derivation["portfolio_id"],
            "PF101"
        )

        self.assertEqual(
            len(derivation["steps"]),
            3
        )

        self.assertEqual(
            len(derivation["steps"][0]["facts"]),
            3
        )

    def test_derivation_conclusions(self):

        result = self.explorer.get_exposure_derivation(
            "C001",
            "FixedIncome"
        )

        steps = result["derivations"][0]["steps"]

        self.assertEqual(
            steps[1]["conclusion"]["knowledge_type"],
            "inferred"
        )

        self.assertEqual(
            steps[2]["conclusion"]["knowledge_type"],
            "inferred"
        )

    def test_multiple_equity_paths(self):

        result = self.explorer.get_exposure_derivation(
            "C001",
            "Equity"
        )

        self.assertEqual(
            result["derivation_count"],
            2
        )

        products = {
            item["product_name"]
            for item in result["derivations"]
        }

        self.assertEqual(
            products,
            {
                "Aurora Retirement Income Capsule",
                "Aurora US Equity Fund"
            }
        )

    def test_unestablished_exposure(self):

        result = self.explorer.get_exposure_derivation(
            "C002",
            "Equity"
        )

        self.assertFalse(
            result["explanation"]["established"]
        )

        self.assertEqual(
            result["derivation_count"],
            0
        )

    def test_class_inheritance(self):

        result = self.explorer.get_class_inheritance(
            "https://example.org/aurora#AuroraBondFund"
        )

        self.assertIn(
            "BondMutualFund",
            result["asserted_types"]
        )

        self.assertIn(
            "MutualFund",
            result["inferred_types"]
        )

        self.assertIn(
            "FinancialProduct",
            result["inferred_types"]
        )

        self.assertIn(
            [
                "BondMutualFund",
                "MutualFund",
                "FinancialProduct"
            ],
            result["inheritance_paths"]
        )

    def test_inference_catalog(self):

        self.assertEqual(
            len(
                self.explorer.get_inference_catalog()
            ),
            305
        )

    def test_filtered_inference_catalog(self):

        rows = self.explorer.get_inference_catalog(
            predicate_uri=(
                "https://example.org/aurora"
                "#customerHasExposureTo"
            )
        )

        self.assertEqual(len(rows), 4)

    def test_both_axioms_enabled(self):

        result = self.explorer.run_axiom_experiment(
            True,
            True
        )

        self.assertEqual(
            result["portfolio_exposures"], 4
        )

        self.assertEqual(
            result["customer_exposures"], 4
        )

        self.assertEqual(
            result["reasoned_triples"], 419
        )

    def test_customer_axiom_disabled(self):

        result = self.explorer.run_axiom_experiment(
            True,
            False
        )

        self.assertEqual(
            result["portfolio_exposures"], 4
        )

        self.assertEqual(
            result["customer_exposures"], 0
        )

    def test_portfolio_axiom_disabled(self):

        result = self.explorer.run_axiom_experiment(
            False,
            True
        )

        self.assertEqual(
            result["portfolio_exposures"], 0
        )

        self.assertEqual(
            result["customer_exposures"], 0
        )

    def test_both_axioms_disabled(self):

        result = self.explorer.run_axiom_experiment(
            False,
            False
        )

        self.assertEqual(
            result["portfolio_exposures"], 0
        )

        self.assertEqual(
            result["customer_exposures"], 0
        )

    def test_experiment_isolation(self):

        asserted_before = set(
            self.knowledge.asserted
        )

        reasoned_before = set(
            self.knowledge.reasoned
        )

        self.explorer.run_axiom_experiment(
            False,
            False
        )

        self.assertEqual(
            asserted_before,
            set(self.knowledge.asserted)
        )

        self.assertEqual(
            reasoned_before,
            set(self.knowledge.reasoned)
        )


if __name__ == "__main__":

    unittest.main()
