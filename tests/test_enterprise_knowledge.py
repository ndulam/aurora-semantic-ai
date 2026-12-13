
import unittest

from rdflib import Namespace

from services.enterprise_knowledge_service import (
    EnterpriseKnowledgeService
)

from services.knowledge_tools import KnowledgeTools

AW = Namespace("https://example.org/aurora#")


class TestEnterpriseKnowledge(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.service = EnterpriseKnowledgeService()

        cls.tools = KnowledgeTools(cls.service)

    def test_customer_profile(self):

        result = self.service.get_customer_profile("C001")

        self.assertEqual(
            result["customer_name"],
            "John Smith"
        )

        self.assertEqual(
            result["portfolios"],
            ["PF101"]
        )

    def test_customer_holdings(self):

        result = self.service.get_customer_holdings("C001")

        products = result["portfolios"][0]["products"]

        self.assertEqual(len(products), 2)

    def test_customer_exposures(self):

        result = self.service.get_customer_exposures("C001")

        exposures = {
            item["asset_class"]
            for item in result["exposures"]
        }

        self.assertEqual(
            exposures,
            {"Cash", "Equity", "FixedIncome"}
        )

    def test_asserted_knowledge(self):

        result = self.service.get_knowledge_type(
            AW.JohnSmith,
            AW.ownsPortfolio,
            AW.PF101
        )

        self.assertEqual(result, "asserted")

    def test_inferred_knowledge(self):

        result = self.service.get_knowledge_type(
            AW.JohnSmith,
            AW.customerHasExposureTo,
            AW.FixedIncome
        )

        self.assertEqual(result, "inferred")

    def test_fixed_income_evidence(self):

        result = self.service.explain_customer_exposure(
            "C001",
            "FixedIncome"
        )

        self.assertTrue(result["established"])

        self.assertEqual(
            len(result["evidence_paths"]),
            1
        )

        self.assertEqual(
            result["evidence_paths"][0]["product_name"],
            "Aurora Retirement Income Capsule"
        )

        self.assertEqual(
            len(result["supporting_axioms"]),
            2
        )

    def test_multiple_evidence_paths(self):

        result = self.service.explain_customer_exposure(
            "C001",
            "Equity"
        )

        self.assertEqual(
            len(result["evidence_paths"]),
            2
        )

    def test_unestablished_exposure(self):

        result = self.service.explain_customer_exposure(
            "C002",
            "Equity"
        )

        self.assertFalse(result["established"])

        self.assertEqual(
            result["knowledge_type"],
            "not_established"
        )

    def test_statement_provenance(self):

        sources = self.service.get_statement_sources(
            AW.JohnSmith,
            AW.ownsPortfolio,
            AW.PF101
        )

        self.assertEqual(len(sources), 1)

        self.assertTrue(
            sources[0].endswith("aurora-instances.ttl")
        )

    def test_context_graph(self):

        graph = self.service.get_exposure_context_graph(
            "C001",
            "FixedIncome"
        )

        self.assertEqual(len(graph), 5)

        self.assertIn(
            (
                AW.JohnSmith,
                AW.customerHasExposureTo,
                AW.FixedIncome
            ),
            graph
        )

    def test_customer_context(self):

        result = self.service.get_customer_context("C001")

        self.assertEqual(
            result["validation"]["status"],
            "ACCEPTED"
        )

        self.assertEqual(
            len(result["explanations"]),
            3
        )

    def test_unknown_tool(self):

        result = self.tools.execute(
            "delete_customer",
            {"customer_id": "C001"}
        )

        self.assertEqual(result["status"], "error")


if __name__ == "__main__":
    unittest.main()
