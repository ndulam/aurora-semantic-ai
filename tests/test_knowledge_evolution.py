import unittest

from pathlib import Path

from rdflib import Namespace, RDF

from services.knowledge_evolution_service import (
    KnowledgeEvolutionService
)


BASE_DIR = Path(
    __file__
).resolve().parents[1]

AW = Namespace(
    "https://example.org/aurora#"
)

CHANGES_DIR = (
        BASE_DIR / "data" / "changes"
)

NEW_PRODUCT = (
        CHANGES_DIR / "01_new_product.ttl"
)

NEW_HOLDING = (
        CHANGES_DIR / "02_sarah_new_holding.ttl"
)

INVALID_PRODUCT = (
        CHANGES_DIR / "03_invalid_product.ttl"
)


class TestKnowledgeEvolution(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.evolution = (
            KnowledgeEvolutionService()
        )

        cls.baseline = (
            cls.evolution.baseline_service
        )

        cls.baseline_asserted = set(
            cls.baseline.asserted
        )

        cls.baseline_reasoned = set(
            cls.baseline.reasoned
        )

        cls.stage1 = cls.evolution.evaluate([
            NEW_PRODUCT
        ])

        if cls.stage1["status"] != "ACCEPTED":

            raise RuntimeError(
                "Product candidate was not accepted."
            )

        cls.product_service = (
            cls.stage1["candidate_service"]
        )

        cls.stage2 = cls.evolution.evaluate(
            [
                NEW_PRODUCT,
                NEW_HOLDING,
            ],
            before_service=cls.product_service
        )

        if cls.stage2["status"] != "ACCEPTED":

            raise RuntimeError(
                "Holding candidate was not accepted."
            )

        cls.holding_service = (
            cls.stage2["candidate_service"]
        )

        cls.stage3 = cls.evolution.evaluate(
            [
                NEW_PRODUCT,
                NEW_HOLDING,
                INVALID_PRODUCT,
            ],
            before_service=cls.holding_service
        )

        cls.stage4 = cls.evolution.evaluate(
            [
                NEW_PRODUCT,
            ],
            before_service=cls.holding_service
        )

        if cls.stage4["status"] != "ACCEPTED":

            raise RuntimeError(
                "Correction candidate was not accepted."
            )

        cls.correction_service = (
            cls.stage4["candidate_service"]
        )

    def test_baseline_triple_count(self):

        self.assertEqual(
            len(self.baseline.asserted),
            114
        )

    def test_baseline_equity_not_established(self):

        result = (
            self.baseline
            .explain_customer_exposure(
                "C002",
                "Equity"
            )
        )

        self.assertFalse(
            result["established"]
        )

    def test_new_product_accepted(self):

        self.assertEqual(
            self.stage1["status"],
            "ACCEPTED"
        )

    def test_new_product_asserted_delta(self):

        delta = self.stage1[
            "changes"
        ]["asserted_changes"]

        self.assertEqual(
            delta["added_count"],
            7
        )

        self.assertEqual(
            delta["removed_count"],
            0
        )

    def test_new_product_classification(self):

        self.assertIn(
            (
                AW.AuroraGlobalDiversifiedIncomeFund,
                RDF.type,
                AW.FinancialProduct
            ),
            self.product_service.reasoned
        )

    def test_product_launch_no_equity_exposure(self):

        result = (
            self.product_service
            .explain_customer_exposure(
                "C002",
                "Equity"
            )
        )

        self.assertFalse(
            result["established"]
        )

    def test_product_launch_no_business_exposure_delta(self):

        delta = self.stage1[
            "changes"
        ]["business_exposure_changes"]

        self.assertEqual(
            delta["added_count"],
            0
        )

    def test_new_holding_accepted(self):

        self.assertEqual(
            self.stage2["status"],
            "ACCEPTED"
        )

    def test_new_holding_asserted_delta(self):

        delta = self.stage2[
            "changes"
        ]["asserted_changes"]

        self.assertEqual(
            delta["added_count"],
            1
        )

    def test_new_portfolio_equity_exposure(self):

        self.assertIn(
            (
                AW.PF102,
                AW.portfolioHasExposureTo,
                AW.Equity
            ),
            self.holding_service.reasoned
        )

    def test_new_customer_equity_exposure(self):

        self.assertIn(
            (
                AW.SarahJohnson,
                AW.customerHasExposureTo,
                AW.Equity
            ),
            self.holding_service.reasoned
        )

    def test_equity_exposure_not_asserted(self):

        self.assertNotIn(
            (
                AW.SarahJohnson,
                AW.customerHasExposureTo,
                AW.Equity
            ),
            self.holding_service.asserted
        )

    def test_business_exposure_delta(self):

        delta = self.stage2[
            "changes"
        ]["business_exposure_changes"]

        self.assertEqual(
            delta["added_count"],
            2
        )

        self.assertEqual(
            delta["removed_count"],
            0
        )

    def test_equity_evidence_path(self):

        result = (
            self.holding_service
            .explain_customer_exposure(
                "C002",
                "Equity"
            )
        )

        self.assertTrue(
            result["established"]
        )

        self.assertEqual(
            len(result["evidence_paths"]),
            1
        )

    def test_fixed_income_evidence_paths(self):

        result = (
            self.holding_service
            .explain_customer_exposure(
                "C002",
                "FixedIncome"
            )
        )

        self.assertEqual(
            len(result["evidence_paths"]),
            2
        )

    def test_evidence_change_detected(self):

        changes = self.stage2[
            "changes"
        ]["evidence_changes"]

        fixed_income = [
            change
            for change in changes
            if (
                    change["customer"]
                    == "SarahJohnson"
                    and
                    change["asset_class"]
                    == "FixedIncome"
            )
        ]

        self.assertEqual(
            len(fixed_income),
            1
        )

        self.assertEqual(
            fixed_income[0]["before_path_count"],
            1
        )

        self.assertEqual(
            fixed_income[0]["after_path_count"],
            2
        )

    def test_invalid_product_rejected(self):

        self.assertEqual(
            self.stage3["status"],
            "REJECTED"
        )

    def test_invalid_candidate_no_service(self):

        self.assertIsNone(
            self.stage3["candidate_service"]
        )

    def test_invalid_candidate_validation_stage(self):

        self.assertEqual(
            self.stage3[
                "pipeline_result"
            ]["stage"],
            "INPUT_VALIDATION"
        )

    def test_holding_correction(self):

        result = (
            self.correction_service
            .explain_customer_exposure(
                "C002",
                "Equity"
            )
        )

        self.assertFalse(
            result["established"]
        )

    def test_correction_removes_inferences(self):

        delta = self.stage4[
            "changes"
        ]["business_exposure_changes"]

        self.assertEqual(
            delta["removed_count"],
            2
        )

    def test_correction_preserves_product(self):

        self.assertIn(
            (
                AW.AuroraGlobalDiversifiedIncomeFund,
                RDF.type,
                AW.FinancialProduct
            ),
            self.correction_service.reasoned
        )

    def test_baseline_asserted_unchanged(self):

        self.assertEqual(
            set(self.baseline.asserted),
            self.baseline_asserted
        )

    def test_baseline_reasoned_unchanged(self):

        self.assertEqual(
            set(self.baseline.reasoned),
            self.baseline_reasoned
        )


if __name__ == "__main__":

    unittest.main()