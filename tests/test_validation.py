
import unittest
from pathlib import Path

from rdflib import Graph, Namespace, Literal, RDF, XSD

from services.validation_service import ValidationService

BASE_DIR = Path(__file__).resolve().parents[1]

AW = Namespace("https://example.org/aurora#")


class TestValidation(unittest.TestCase):

    def setUp(self):

        self.graph = Graph()

        self.graph.parse(
            BASE_DIR / "ontology" / "aurora-ontology.ttl"
        )

        self.validator = ValidationService()

    def test_valid_graph(self):

        result = self.validator.validate_graph(
            self.graph
        )

        self.assertTrue(result["conforms"])

    def test_missing_portfolio_id(self):

        self.graph.remove((
            AW.PF101,
            AW.portfolioId,
            None
        ))

        result = self.validator.validate_graph(
            self.graph
        )

        self.assertFalse(result["conforms"])

    def test_invalid_market_value(self):

        self.graph.set((
            AW.PF101,
            AW.marketValue,
            Literal("Banana")
        ))

        result = self.validator.validate_graph(
            self.graph
        )

        self.assertFalse(result["conforms"])

    def test_negative_market_value(self):

        self.graph.set((
            AW.PF101,
            AW.marketValue,
            Literal(-100, datatype=XSD.integer)
        ))

        result = self.validator.validate_graph(
            self.graph
        )

        self.assertFalse(result["conforms"])

    def test_multiple_portfolio_ids(self):

        self.graph.add((
            AW.PF101,
            AW.portfolioId,
            Literal("DUPLICATE-ID")
        ))

        result = self.validator.validate_graph(
            self.graph
        )

        self.assertFalse(result["conforms"])

    def test_missing_owner(self):

        self.graph.remove((
            None,
            AW.ownsPortfolio,
            AW.PF101
        ))

        result = self.validator.validate_graph(
            self.graph
        )

        self.assertFalse(result["conforms"])

    def test_invalid_product_reference(self):

        self.graph.add((
            AW.PF101,
            AW.holdsProduct,
            AW.UnknownProduct
        ))

        result = self.validator.validate_graph(
            self.graph
        )

        self.assertFalse(result["conforms"])

    def test_invalid_portfolio(self):

        self.graph.add((
            AW.PF999,
            RDF.type,
            AW.Portfolio
        ))

        result = self.validator.validate_graph(
            self.graph
        )

        self.assertFalse(result["conforms"])
        self.assertGreaterEqual(
            result["violation_count"],
            4
        )


if __name__ == "__main__":
    unittest.main()
