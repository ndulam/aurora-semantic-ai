
import unittest

from rdflib import Graph, Namespace, RDF, Literal

from services.enterprise_knowledge_service import (
    EnterpriseKnowledgeService
)

from services.entity_resolution_service import (
    EntityResolutionService
)

from services.knowledge_tools import KnowledgeTools

from services.openai_tool_definitions import (
    build_tool_definitions
)

AW = Namespace("https://example.org/aurora#")


class TestAgentTools(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.service = EnterpriseKnowledgeService()

        cls.resolver = EntityResolutionService(
            cls.service
        )

        cls.tools = KnowledgeTools(cls.service)

    def test_resolve_full_name(self):

        result = self.resolver.resolve_customer(
            "John Smith"
        )

        self.assertEqual(
            result["resolution_status"],
            "resolved"
        )

        self.assertEqual(
            result["customer"]["customer_id"],
            "C001"
        )

    def test_resolve_first_name(self):

        result = self.resolver.resolve_customer("Sarah")

        self.assertEqual(
            result["customer"]["customer_id"],
            "C002"
        )

    def test_resolve_case_insensitive(self):

        result = self.resolver.resolve_customer(
            "JOHN SMITH"
        )

        self.assertEqual(
            result["customer"]["customer_id"],
            "C001"
        )

    def test_resolve_customer_id(self):

        result = self.resolver.resolve_customer("C002")

        self.assertEqual(
            result["customer"]["customer_name"],
            "Sarah Johnson"
        )

    def test_unknown_customer(self):

        result = self.resolver.resolve_customer(
            "Michael Brown"
        )

        self.assertEqual(
            result["resolution_status"],
            "not_found"
        )

    def test_ambiguous_customer(self):

        resolver = EntityResolutionService(
            self.service
        )

        # Use a separate graph to avoid modifying
        # the shared validated graph.

        resolver.graph = Graph()

        for triple in self.service.reasoned:
            resolver.graph.add(triple)

        resolver.graph.add(
            (AW.JohnBrown, RDF.type, AW.Customer)
        )

        resolver.graph.add(
            (
                AW.JohnBrown,
                AW.customerId,
                Literal("C003")
            )
        )

        resolver.graph.add(
            (
                AW.JohnBrown,
                AW.customerName,
                Literal("John Brown")
            )
        )

        result = resolver.resolve_customer("John")

        self.assertEqual(
            result["resolution_status"],
            "ambiguous"
        )

        self.assertEqual(
            len(result["candidates"]),
            2
        )

    def test_tool_definition_count(self):

        definitions = build_tool_definitions(
            self.service
        )

        self.assertEqual(len(definitions), 6)

    def test_asset_classes_from_graph(self):

        definitions = build_tool_definitions(
            self.service
        )

        definition = next(
            item
            for item in definitions
            if item["name"] == "explain_customer_exposure"
        )

        asset_classes = (
            definition["parameters"]
            ["properties"]
            ["asset_class"]
            ["enum"]
        )

        self.assertEqual(
            set(asset_classes),
            {"Equity", "FixedIncome", "Cash"}
        )

    def test_missing_tool_argument(self):

        result = self.tools.execute(
            "get_customer_profile",
            {}
        )

        self.assertEqual(result["status"], "error")

    def test_extra_tool_argument(self):

        result = self.tools.execute(
            "get_customer_profile",
            {
                "customer_id": "C001",
                "unexpected": "value"
            }
        )

        self.assertEqual(result["status"], "error")

    def test_invalid_argument_type(self):

        result = self.tools.execute(
            "get_customer_profile",
            {"customer_id": 123}
        )

        self.assertEqual(result["status"], "error")

    def test_unavailable_tool(self):

        result = self.tools.execute(
            "delete_customer",
            {"customer_id": "C001"}
        )

        self.assertEqual(result["status"], "error")


if __name__ == "__main__":
    unittest.main()
