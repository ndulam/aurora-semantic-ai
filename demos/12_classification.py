
from pathlib import Path
from rdflib import Graph
from owlrl import DeductiveClosure, OWLRL_Semantics

BASE_DIR = Path(__file__).resolve().parents[1]

graph = Graph()

graph.parse(
    BASE_DIR / "ontology" / "aurora-ontology.ttl"
)

graph.parse(
    BASE_DIR / "ontology" / "exposure-classification.ttl"
)

QUERY = """
PREFIX aw: <https://example.org/aurora#>

SELECT ?portfolio
WHERE {
    ?portfolio a aw:EquityExposedPortfolio .
}
ORDER BY ?portfolio
"""


def show_results(title):
    print(f"\n--- {title} ---")

    rows = list(graph.query(QUERY))

    for row in rows:
        print(str(row.portfolio).split("#")[-1])

    print("Total results:", len(rows))


show_results("BEFORE REASONING")

DeductiveClosure(OWLRL_Semantics).expand(graph)

show_results("AFTER REASONING")
