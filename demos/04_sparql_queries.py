
from pathlib import Path
from rdflib import Graph

BASE_DIR = Path(__file__).resolve().parents[1]

graph = Graph()
graph.parse(BASE_DIR / "ontology" / "aurora-ontology.ttl")

PREFIXES = """
PREFIX aw: <https://example.org/aurora#>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
"""


def run_query(title, query):
    print(f"\n--- {title} ---")

    results = graph.query(PREFIXES + query)

    print(" | ".join(str(v) for v in results.vars))
    print("-" * 60)

    count = 0

    for row in results:
        values = [
            str(value).replace(
                "https://example.org/aurora#", ""
            )
            if value is not None else ""
            for value in row
        ]

        print(" | ".join(values))
        count += 1

    print("Total results:", count)


run_query(
    "All customers",
    """
    SELECT ?customerId ?name
    WHERE {
        ?customer a aw:Customer .
        ?customer aw:customerId ?customerId .
        ?customer aw:customerName ?name .
    }
    ORDER BY ?customerId
    """
)

run_query(
    "Customer portfolio values",
    """
    SELECT ?name ?portfolioId ?value
    WHERE {
        ?customer aw:customerName ?name .
        ?customer aw:ownsPortfolio ?portfolio .
        ?portfolio aw:portfolioId ?portfolioId .
        ?portfolio aw:marketValue ?value .
    }
    ORDER BY ?name
    """
)

run_query(
    "Customer investments",
    """
    SELECT ?name ?productName
    WHERE {
        ?customer aw:customerName ?name .
        ?customer aw:ownsPortfolio ?portfolio .
        ?portfolio aw:holdsProduct ?product .
        ?product aw:productName ?productName .
    }
    ORDER BY ?name ?productName
    """
)

run_query(
    "High-value portfolios",
    """
    SELECT ?name ?value
    WHERE {
        ?customer aw:customerName ?name .
        ?customer aw:ownsPortfolio ?portfolio .
        ?portfolio aw:marketValue ?value .

        FILTER (?value > 200000)
    }
    """
)

run_query(
    "Total portfolio market value",
    """
    SELECT (SUM(?value) AS ?totalValue)
    WHERE {
        ?portfolio a aw:Portfolio .
        ?portfolio aw:marketValue ?value .
    }
    """
)

run_query(
    "Business glossary",
    """
    SELECT ?concept ?definition
    WHERE {
        ?concept a owl:Class .
        ?concept rdfs:comment ?definition .
    }
    ORDER BY ?concept
    """
)

run_query(
    "Class hierarchy",
    """
    SELECT ?child ?parent
    WHERE {
        ?child rdfs:subClassOf ?parent .
    }
    ORDER BY ?child
    """
)

run_query(
    "Relationship definitions",
    """
    SELECT ?property ?domain ?range
    WHERE {
        ?property a owl:ObjectProperty .
        ?property rdfs:domain ?domain .
        ?property rdfs:range ?range .
    }
    ORDER BY ?property
    """
)

run_query(
    "Explicit financial product instances",
    """
    SELECT ?product
    WHERE {
        ?product a aw:FinancialProduct .
    }
    """
)

run_query(
    "Financial products through hierarchy",
    """
    SELECT DISTINCT ?product
    WHERE {
        ?product rdf:type/rdfs:subClassOf* aw:FinancialProduct .
    }
    ORDER BY ?product
    """
)

run_query(
    "Direct fixed-income exposure",
    """
    SELECT ?name
    WHERE {
        ?customer aw:customerName ?name .
        ?customer aw:customerHasExposureTo aw:FixedIncome .
    }
    """
)

run_query(
    "Fixed-income exposure through traversal",
    """
    SELECT DISTINCT ?name
    WHERE {
        ?customer aw:customerName ?name .

        ?customer aw:ownsPortfolio ?portfolio .
        ?portfolio aw:holdsProduct ?product .
        ?product aw:providesExposureTo aw:FixedIncome .
    }
    ORDER BY ?name
    """
)