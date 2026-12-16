
import json
import unittest

from rdflib import Graph
from rdflib.compare import isomorphic

from services.enterprise_knowledge_service import (
    EnterpriseKnowledgeService,
)

from services.context_explorer_service import (
    ContextExplorerService,
)


class TestContextExplorer(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.knowledge = EnterpriseKnowledgeService()

        cls.explorer = ContextExplorerService(
            cls.knowledge
        )

    def test_customer_discovery(self):

        customers = self.explorer.get_customers()

        self.assertEqual(
            {item["customer_id"] for item in customers},
            {"C001", "C002"},
        )

    def test_asset_class_discovery(self):

        self.assertEqual(
            set(self.explorer.get_asset_classes()),
            {"Cash", "Equity", "FixedIncome"},
        )

    def test_fixed_income_context(self):

        result = self.explorer.build_exposure_context(
            "C001", "FixedIncome"
        )

        self.assertEqual(
            result["metrics"]["context_triples"], 5
        )

    def test_fixed_income_composition(self):

        result = self.explorer.build_exposure_context(
            "C001", "FixedIncome"
        )

        self.assertEqual(
            result["metrics"]["asserted_triples"], 3
        )

        self.assertEqual(
            result["metrics"]["inferred_triples"], 2
        )

    def test_fixed_income_evidence(self):

        result = self.explorer.build_exposure_context(
            "C001", "FixedIncome"
        )

        self.assertEqual(
            result["metrics"]["evidence_path_count"], 1
        )

        self.assertEqual(
            result["payload"]["evidence_paths"][0][
                "product_name"
            ],
            "Aurora Retirement Income Capsule",
        )

    def test_equity_context(self):

        result = self.explorer.build_exposure_context(
            "C001", "Equity"
        )

        self.assertEqual(
            result["metrics"]["context_triples"], 7
        )

        self.assertEqual(
            result["metrics"]["evidence_path_count"], 2
        )

    def test_sarah_fixed_income(self):

        result = self.explorer.build_exposure_context(
            "C002", "FixedIncome"
        )

        self.assertTrue(
            result["payload"]["established"]
        )

        self.assertEqual(
            result["payload"]["evidence_paths"][0][
                "product_name"
            ],
            "Aurora Bond Fund",
        )

    def test_unestablished_exposure(self):

        result = self.explorer.build_exposure_context(
            "C002", "Equity"
        )

        self.assertFalse(
            result["payload"]["established"]
        )

        self.assertEqual(
            result["payload"]["knowledge_type"],
            "not_established",
        )

        self.assertEqual(
            result["metrics"]["context_triples"], 0
        )

        self.assertEqual(
            result["metrics"]["evidence_path_count"], 0
        )

    def test_context_relevance(self):

        result = self.explorer.build_exposure_context(
            "C001", "FixedIncome"
        )

        labels = {
            node["label"]
            for node in result["graph"]["nodes"]
        }

        self.assertNotIn(
            "Aurora US Equity Fund", labels
        )

        self.assertNotIn(
            "Sarah Johnson", labels
        )

    def test_customer_overview(self):

        result = self.explorer.build_customer_context(
            "C001"
        )

        self.assertEqual(
            result["metrics"]["context_triples"], 13
        )

        self.assertEqual(
            result["metrics"]["asserted_triples"], 7
        )

        self.assertEqual(
            result["metrics"]["inferred_triples"], 6
        )

    def test_customer_overview_exposures(self):

        result = self.explorer.build_customer_context(
            "C001"
        )

        exposures = {
            item["asset_class"]
            for item in result["payload"]["exposures"]
        }

        self.assertEqual(
            exposures,
            {"Cash", "Equity", "FixedIncome"},
        )

    def test_axiom_provenance(self):

        result = self.explorer.build_exposure_context(
            "C001", "FixedIncome"
        )

        axioms = result["payload"]["supporting_axioms"]

        self.assertEqual(len(axioms), 2)

        for axiom in axioms:

            self.assertTrue(
                any(
                    source.endswith("aurora-schema.ttl")
                    for source in axiom["source_files"]
                )
            )

    def test_fact_provenance(self):

        result = self.explorer.build_exposure_context(
            "C001", "FixedIncome"
        )

        facts = result["payload"][
            "evidence_paths"
        ][0]["supporting_facts"]

        for fact in facts:

            self.assertTrue(
                any(
                    source.endswith("aurora-instances.ttl")
                    for source in fact["source_files"]
                )
            )

    def test_json_serialization(self):

        result = self.explorer.build_exposure_context(
            "C001", "FixedIncome"
        )

        decoded = json.loads(
            result["payload_json"]
        )

        self.assertEqual(
            decoded, result["payload"]
        )

    def test_turtle_serialization(self):

        result = self.explorer.build_exposure_context(
            "C001", "FixedIncome"
        )

        graph = Graph()

        graph.parse(
            data=result["turtle"],
            format="turtle",
        )

        expected = (
            self.knowledge.get_exposure_context_graph(
                "C001", "FixedIncome"
            )
        )

        self.assertTrue(
            isomorphic(graph, expected)
        )

    def test_reduction_percentage(self):

        result = self.explorer.build_exposure_context(
            "C001", "FixedIncome"
        )

        self.assertEqual(
            result["metrics"]["reduction_percentage"],
            98.81,
        )

    def test_validation_status(self):

        result = self.explorer.build_exposure_context(
            "C001", "FixedIncome"
        )

        self.assertEqual(
            result["payload"]["validation_status"],
            "ACCEPTED",
        )

    def test_unknown_customer(self):

        with self.assertRaises(LookupError):

            self.explorer.build_exposure_context(
                "C999", "Equity"
            )

    def test_unknown_asset_class(self):

        with self.assertRaises(LookupError):

            self.explorer.build_exposure_context(
                "C001", "UnknownAsset"
            )

    def test_graph_isolation(self):

        asserted_before = set(
            self.knowledge.asserted
        )

        reasoned_before = set(
            self.knowledge.reasoned
        )

        self.explorer.build_exposure_context(
            "C001", "Equity"
        )

        self.explorer.build_customer_context(
            "C002"
        )

        self.assertEqual(
            asserted_before,
            set(self.knowledge.asserted),
        )

        self.assertEqual(
            reasoned_before,
            set(self.knowledge.reasoned),
        )


if __name__ == "__main__":
    unittest.main()
