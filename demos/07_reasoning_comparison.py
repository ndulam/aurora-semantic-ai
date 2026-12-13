
from pathlib import Path
from rdflib import Graph
from owlrl import DeductiveClosure, OWLRL_Semantics

BASE_DIR = Path(__file__).resolve().parents[1]

asserted = Graph()
asserted.parse(
    BASE_DIR / "ontology" / "aurora-ontology.ttl"
)

reasoned = Graph()

for triple in asserted:
    reasoned.add(triple)

PREFIXES = """
PREFIX aw: <https://example.org/aurora#>
"""


def run_query(graph, title, query):
    print(f"\n--- {title} ---")

    rows = list(graph.query(PREFIXES + query))

    for row in rows:
        print(" | ".join(
            str(value).replace(
                "https://example.org/aurora#", ""
            )
            for value in row
        ))

    print("Total results:", len(rows))


PRODUCT_QUERY = """
SELECT ?product
WHERE {
    ?product a aw:FinancialProduct .
}
ORDER BY ?product
"""

EXPOSURE_QUERY = """
SELECT DISTINCT ?name
WHERE {
    ?customer aw:customerName ?name .
    ?customer aw:customerHasExposureTo aw:FixedIncome .
}
ORDER BY ?name
"""

# Before reasoning
run_query(
    asserted,
    "Financial products BEFORE reasoning",
    PRODUCT_QUERY
)

run_query(
    asserted,
    "Fixed-income exposure BEFORE reasoning",
    EXPOSURE_QUERY
)

# Execute reasoning
DeductiveClosure(OWLRL_Semantics).expand(reasoned)

# After reasoning - same queries
run_query(
    reasoned,
    "Financial products AFTER reasoning",
    PRODUCT_QUERY
)

run_query(
    reasoned,
    "Fixed-income exposure AFTER reasoning",
    EXPOSURE_QUERY
)
