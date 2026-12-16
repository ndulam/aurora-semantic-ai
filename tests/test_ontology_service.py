
import unittest

from pathlib import Path

from rdflib import Graph

from services.ontology_service import OntologyService


BASE_DIR = Path(__file__).resolve().parents[1]


class TestOntologyService(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.graph = Graph()

        cls.graph.parse(
            BASE_DIR
            / "ontology"
            / "aurora-schema.ttl",
            format="turtle"
        )

        cls.service = OntologyService(
            cls.graph
        )

    def test_class_count(self):

        self.assertEqual(
            len(self.service.get_classes()),
            8
        )

    def test_object_property_count(self):

        self.assertEqual(
            len(
                self.service.get_object_properties()
            ),
            5
        )

    def test_data_property_count(self):

        self.assertEqual(
            len(
                self.service.get_data_properties()
            ),
            6
        )

    def test_property_chain_count(self):

        self.assertEqual(
            len(
                self.service.get_property_chains()
            ),
            2
        )

    def test_class_hierarchy(self):

        relationships = {
            (
                item["child"],
                item["parent"]
            )
            for item
            in self.service.get_class_hierarchy()
        }

        expected = {
            ("MutualFund", "FinancialProduct"),
            ("ETF", "FinancialProduct"),
            ("EquityMutualFund", "MutualFund"),
            ("BondMutualFund", "MutualFund")
        }

        self.assertEqual(
            relationships,
            expected
        )

    def test_class_definitions(self):

        classes = self.service.get_classes()

        for item in classes:

            with self.subTest(
                    business_class=item["class"]
            ):

                self.assertTrue(
                    item["definition"].strip()
                )

    def test_object_property_domain_range(self):

        properties = {
            item["property"]: item
            for item
            in self.service.get_object_properties()
        }

        owns_portfolio = properties[
            "ownsPortfolio"
        ]

        self.assertEqual(
            owns_portfolio["domain"],
            ["Customer"]
        )

        self.assertEqual(
            owns_portfolio["range"],
            ["Portfolio"]
        )

    def test_data_property_datatype(self):

        properties = {
            item["property"]: item
            for item
            in self.service.get_data_properties()
        }

        market_value = properties[
            "marketValue"
        ]

        self.assertEqual(
            market_value["domain"],
            ["Portfolio"]
        )

        self.assertEqual(
            market_value["range"],
            ["decimal"]
        )

    def test_portfolio_property_chain(self):

        chains = {
            item["conclusion"]: item["premises"]
            for item
            in self.service.get_property_chains()
        }

        self.assertEqual(
            chains["portfolioHasExposureTo"],
            [
                "holdsProduct",
                "providesExposureTo"
            ]
        )

    def test_customer_property_chain(self):

        chains = {
            item["conclusion"]: item["premises"]
            for item
            in self.service.get_property_chains()
        }

        self.assertEqual(
            chains["customerHasExposureTo"],
            [
                "ownsPortfolio",
                "portfolioHasExposureTo"
            ]
        )

    def test_ontology_metadata(self):

        metadata = self.service.get_metadata()

        self.assertEqual(
            metadata["namespace"],
            "https://example.org/aurora#"
        )

        ontology_iris = {
            item["ontology_iri"]
            for item in metadata["ontologies"]
        }

        self.assertIn(
            "https://example.org/aurora",
            ontology_iris
        )

    def test_graph_not_modified(self):

        before = set(self.graph)

        self.service.get_metadata()
        self.service.get_classes()
        self.service.get_class_hierarchy()
        self.service.get_object_properties()
        self.service.get_data_properties()
        self.service.get_property_chains()
        self.service.get_statistics()

        self.assertEqual(
            before,
            set(self.graph)
        )


if __name__ == "__main__":

    unittest.main()
