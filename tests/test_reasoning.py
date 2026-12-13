
import unittest

from rdflib import Namespace, RDF
from services.reasoning_service import ReasoningService

AW = Namespace("https://example.org/aurora#")


class TestReasoning(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.service = ReasoningService()

        cls.asserted = cls.service.get_graph(
            inferred=False
        )

        cls.reasoned = cls.service.get_graph(
            inferred=True
        )

    def test_class_inheritance(self):

        triple = (
            AW.AuroraUSEquityFund,
            RDF.type,
            AW.FinancialProduct
        )

        self.assertNotIn(triple, self.asserted)
        self.assertIn(triple, self.reasoned)

    def test_portfolio_exposure(self):

        self.assertIn(
            (
                AW.PF101,
                AW.portfolioHasExposureTo,
                AW.Equity
            ),
            self.reasoned
        )

    def test_customer_exposure(self):

        self.assertIn(
            (
                AW.JohnSmith,
                AW.customerHasExposureTo,
                AW.FixedIncome
            ),
            self.reasoned
        )

    def test_cash_exposure(self):

        self.assertIn(
            (
                AW.JohnSmith,
                AW.customerHasExposureTo,
                AW.Cash
            ),
            self.reasoned
        )

    def test_unestablished_exposure(self):

        self.assertNotIn(
            (
                AW.SarahJohnson,
                AW.customerHasExposureTo,
                AW.Equity
            ),
            self.reasoned
        )

    def test_asserted_graph_unchanged(self):

        self.assertEqual(len(self.asserted), 114)

    def test_customer_exposure_count(self):

        exposures = list(
            self.reasoned.subject_objects(
                AW.customerHasExposureTo
            )
        )

        self.assertEqual(len(exposures), 4)


if __name__ == "__main__":
    unittest.main()
