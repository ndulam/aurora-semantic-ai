
from pathlib import Path

from rdflib import Graph, Namespace

BASE_DIR = Path(__file__).resolve().parents[1]

AW = Namespace("https://example.org/aurora#")

graph = Graph()

graph.parse(
    BASE_DIR / "ontology" / "aurora-schema.ttl"
)

graph.parse(
    BASE_DIR / "data" / "aurora-instances.ttl"
)

QUERY = """
PREFIX aw: <https://example.org/aurora#>

SELECT DISTINCT ?customer ?portfolio ?product ?asset
WHERE {
    ?customer aw:ownsPortfolio ?portfolio .

    ?portfolio aw:holdsProduct ?product .

    ?product aw:providesExposureTo ?asset .
}
ORDER BY ?portfolio ?product
"""

results = graph.query(
    QUERY,
    initBindings={
        "customer": AW.JohnSmith,
        "asset": AW.FixedIncome
    }
)

print("--- FIXED-INCOME EVIDENCE ---")

for row in results:

    print("Customer:", row.customer)
    print("Portfolio:", row.portfolio)
    print("Product:", row.product)
    print("Asset class:", row.asset)
    print()
