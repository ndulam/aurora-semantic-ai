from services.reasoning_service import ReasoningService
from pathlib import Path
from rdflib import Graph, Literal

BASE_DIR = Path(__file__).resolve().parents[1]


class KnowledgeService:

    PREFIXES = """
    PREFIX aw: <https://example.org/aurora#>
    PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    PREFIX owl: <http://www.w3.org/2002/07/owl#>
    """

    def __init__(self, enable_reasoning=True):

        self.reasoner = ReasoningService()

        self.graph = self.reasoner.get_graph(
            inferred=enable_reasoning
        )

    def _query(self, query, bindings=None):
        results = self.graph.query(
            self.PREFIXES + query,
            initBindings=bindings or {}
        )

        return [
            {
                str(key): str(value)
                for key, value in row.asdict().items()
            }
            for row in results
        ]

    def get_customers(self):
        return self._query("""
            SELECT ?customerId ?name
            WHERE {
                ?customer a aw:Customer .
                ?customer aw:customerId ?customerId .
                ?customer aw:customerName ?name .
            }
            ORDER BY ?customerId
        """)

    def get_customer_holdings(self, customer_id):
        return self._query(
            """
            SELECT ?portfolioId ?productId ?productName
            WHERE {
                ?customer aw:customerId ?requestedId .
                ?customer aw:ownsPortfolio ?portfolio .
                ?portfolio aw:portfolioId ?portfolioId .
                ?portfolio aw:holdsProduct ?product .
                ?product aw:productId ?productId .
                ?product aw:productName ?productName .
            }
            ORDER BY ?portfolioId ?productId
            """,
            {"requestedId": Literal(customer_id)}
        )

    def get_exposure_evidence(self, customer_id):
        return self._query(
            """
            SELECT DISTINCT
                ?name ?portfolioId ?productName ?asset
            WHERE {
                ?customer aw:customerId ?requestedId .
                ?customer aw:customerName ?name .
                ?customer aw:ownsPortfolio ?portfolio .
                ?portfolio aw:portfolioId ?portfolioId .
                ?portfolio aw:holdsProduct ?product .
                ?product aw:productName ?productName .
                ?product aw:providesExposureTo ?asset .
            }
            ORDER BY ?productName ?asset
            """,
            {"requestedId": Literal(customer_id)}
        )

    def get_customer_exposures(self, customer_id):

        return self._query(
            """
            SELECT DISTINCT ?name ?asset
            WHERE {
                ?customer aw:customerId ?requestedId .
                ?customer aw:customerName ?name .
                ?customer aw:customerHasExposureTo ?asset .
            }
            ORDER BY ?asset
            """,
            {"requestedId": Literal(customer_id)}
        )

    def get_reasoning_statistics(self):
        return self.reasoner.get_statistics()