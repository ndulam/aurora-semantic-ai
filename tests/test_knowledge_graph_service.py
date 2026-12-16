
import unittest

from services.enterprise_knowledge_service import (
    EnterpriseKnowledgeService
)

from services.knowledge_graph_service import (
    KnowledgeGraphService
)


class TestKnowledgeGraphService(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.knowledge = EnterpriseKnowledgeService()

        cls.service = KnowledgeGraphService(
            cls.knowledge
        )

    def test_business_entity_count(self):

        self.assertEqual(
            len(self.service.get_nodes()),
            10
        )

    def test_entity_categories(self):

        data = self.service.get_graph_data()

        self.assertEqual(
            data["statistics"]["categories"],
            {
                "Customer": 2,
                "Portfolio": 2,
                "Financial Product": 3,
                "Asset Class": 3
            }
        )

    def test_customer_discovery(self):

        customers = self.service.get_customers()

        self.assertEqual(
            {
                item["customer_id"]
                for item in customers
            },
            {"C001", "C002"}
        )

    def test_asserted_edges(self):

        data = self.service.get_graph_data(
            include_inferred=False
        )

        self.assertEqual(
            data["statistics"]["asserted_edges"],
            10
        )

        self.assertEqual(
            data["statistics"]["inferred_edges"],
            0
        )

    def test_reasoned_edges(self):

        data = self.service.get_graph_data(
            include_inferred=True
        )

        self.assertEqual(
            data["statistics"]["edges"],
            18
        )

        self.assertEqual(
            data["statistics"]["inferred_edges"],
            8
        )

    def test_inferred_customer_exposure(self):

        data = self.service.get_graph_data(
            include_inferred=True
        )

        matching = [
            edge
            for edge in data["edges"]
            if edge["source_label"] == "John Smith"
               and edge["target_label"] == "FixedIncome"
               and edge["relationship"]
               == "customerHasExposureTo"
        ]

        self.assertEqual(len(matching), 1)

        self.assertEqual(
            matching[0]["knowledge_type"],
            "inferred"
        )

    def test_john_customer_filter(self):

        data = self.service.get_graph_data(
            customer_id="C001",
            include_inferred=True
        )

        self.assertEqual(
            data["statistics"]["nodes"],
            7
        )

        self.assertEqual(
            data["statistics"]["asserted_edges"],
            7
        )

        self.assertEqual(
            data["statistics"]["inferred_edges"],
            6
        )

        labels = {
            node["label"]
            for node in data["nodes"]
        }

        self.assertNotIn(
            "Sarah Johnson",
            labels
        )

    def test_sarah_customer_filter(self):

        data = self.service.get_graph_data(
            customer_id="C002",
            include_inferred=True
        )

        self.assertEqual(
            data["statistics"]["nodes"],
            4
        )

        self.assertEqual(
            data["statistics"]["asserted_edges"],
            3
        )

        self.assertEqual(
            data["statistics"]["inferred_edges"],
            2
        )

    def test_entity_attributes(self):

        details = self.service.get_entity_details(
            "https://example.org/aurora#JohnSmith"
        )

        attributes = {
            item["attribute"]: item["value"]
            for item in details["attributes"]
        }

        self.assertEqual(
            attributes["customerId"],
            "C001"
        )

        self.assertEqual(
            attributes["customerName"],
            "John Smith"
        )

    def test_inferred_entity_types(self):

        details = self.service.get_entity_details(
            "https://example.org/aurora#AuroraBondFund",
            include_inferred=True
        )

        self.assertIn(
            "BondMutualFund",
            details["asserted_types"]
        )

        self.assertIn(
            "FinancialProduct",
            details["inferred_types"]
        )

        self.assertIn(
            "MutualFund",
            details["inferred_types"]
        )

    def test_asserted_edge_provenance(self):

        data = self.service.get_graph_data()

        for edge in data["edges"]:

            self.assertTrue(
                any(
                    source.endswith(
                        "aurora-instances.ttl"
                    )
                    for source in edge["source_files"]
                )
            )

    def test_inferred_edge_provenance(self):

        data = self.service.get_graph_data(
            include_inferred=True
        )

        for edge in data["edges"]:

            if edge["knowledge_type"] == "inferred":

                self.assertEqual(
                    edge["source_files"],
                    []
                )

    def test_unknown_entity(self):

        with self.assertRaises(LookupError):

            self.service.get_entity_details(
                "https://example.org/aurora#Unknown"
            )

    def test_unknown_customer(self):

        with self.assertRaises(LookupError):

            self.service.get_graph_data(
                customer_id="C999"
            )

    def test_edges_reference_existing_nodes(self):

        data = self.service.get_graph_data(
            include_inferred=True
        )

        node_ids = {
            node["id"]
            for node in data["nodes"]
        }

        for edge in data["edges"]:

            self.assertIn(
                edge["source"],
                node_ids
            )

            self.assertIn(
                edge["target"],
                node_ids
            )

    def test_graphs_not_modified(self):

        asserted_before = set(
            self.knowledge.asserted
        )

        reasoned_before = set(
            self.knowledge.reasoned
        )

        self.service.get_graph_data()

        self.service.get_graph_data(
            customer_id="C001",
            include_inferred=True
        )

        self.service.get_entity_details(
            "https://example.org/aurora#JohnSmith",
            include_inferred=True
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
